"""Profile source tables and source-specific record boundaries. Python 3.11+."""
import csv
import hashlib
import io
import itertools
import json
import re
import sys
import zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pyreadr
from openpyxl import load_workbook
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'docs/profiles'
DEST.mkdir(exist_ok=True)
MISSING=['','null','NULL','NA','N/A','NaN','NO DATA','[x]','[z]','.']
CITIES='Mumbai|Delhi|Bengaluru|Chennai|Noida|Gurugram|Hyderabad|Pune|Kolkata|Ahmedabad|London|Manchester|Coventry|Birmingham|Edinburgh|Glasgow|Berlin|Munich|Frankfurt|Paris|Amsterdam|Barcelona|Madrid|Milan|Zurich|Dublin|New York|Los Angeles|San Francisco|Chicago|Boston|Seattle|Miami|Toronto|Vancouver|Singapore|Hong Kong|Tokyo|Osaka|Seoul|Shanghai|Beijing|Bangkok|Sydney|Melbourne|Dubai|Abu Dhabi|Riyadh|Cape Town|São Paulo'.split('|')

def profile(df):
    # Count duplicates on the reader's original values, prior to sentinel mapping.
    result=dict(rows=len(df),columns=df.shape[1],duplicate_full_row_excess=int(df.duplicated().sum()),fields={})
    for c in df:
        series=df[c]
        blank=series.isna()|series.isin(MISSING)
        vals=series[~blank]
        kind=str(series.dtype)
        if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
            nums=pd.to_numeric(vals,errors='coerce')
            kind='empty' if vals.empty else 'numeric' if nums.notna().all() else 'text or mixed'
        result['fields'][str(c)]=dict(type=kind,missing=int(blank.sum()))
        if c.lower() in {'date','time','tariffdatetime','week_end_date','time period','transaction_timestamp','rent_approval_date','ref_date','daynum','timestamp','startmon','week','day','year'} and len(vals):
            if c.lower()=='date' and isinstance(vals.iloc[0],str) and '/' in vals.iloc[0]:
                vals=pd.to_datetime(vals,format='%m/%d/%Y')
            elif kind=='numeric':
                vals=pd.to_numeric(vals)
            result['fields'][str(c)]['range']=[str(vals.min()),str(vals.max())]
        if c.lower() in {'market_id','commodity_id','admin1','town','regionid','area code','store_num','upc','hhnum','basket_id','household_id','vehid','eventid','regionname','location','transaction type','priceflag','pricetype','currency'}:
            result['fields'][str(c)]['distinct']=int(vals.nunique())
    return result

def read_csv(stream,**opts):
    return pd.read_csv(stream,dtype=str,keep_default_na=False,encoding=opts.pop('encoding','utf-8-sig'),**opts)

def inspect(path):
    with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    result=dict(path=path.relative_to(ROOT).as_posix(),bytes=path.stat().st_size,sha256=sha,tables={})
    tables=result['tables']
    n=path.name
    if path.suffix=='.csv':
        skip=3 if n.endswith('_weather.csv') else 1 if n=='hk_rents.csv' else 0
        df=read_csv(path,skiprows=skip)
        tables['data']=profile(df)
        if n=='zurich.csv':result['waves']=sorted(df.StichtagDatMonat.unique())
        if n=='hk_rents.csv': result['months']=[df.Month.iloc[0],df.Month.iloc[-1]]
        if n=='zillow_city.csv':
            states=dict(zip(CITIES[26:33],['NY','CA','CA','IL','MA','WA','FL']))
            result['cities']={}
            for city,state in states.items():
                row,=df[(df.RegionName==city)&(df.State==state)].to_dict('records')
                dates=[d for d in row if re.fullmatch(r'\d{4}-\d\d-\d\d',d) and row[d]]
                result['cities'][city]=[row['RegionID'],min(dates),max(dates),len(dates)]
        if n=='Mumbai_property_details.csv':result['transaction_types']=df['Transaction Type'].value_counts().to_dict()
        if n.startswith('wfp'):result['coverage']={c:sorted(df[c].unique()) for c in ['admin1','currency','pricetype','priceflag']}
    elif path.suffix=='.parquet':
        with duckdb.connect(config={'threads':2,'memory_limit':'2GB'}) as db:
            db.read_parquet(str(path)).create_view('records')
            schema=db.execute('describe records').fetchall()
            columns=['"'+c[0]+'"' for c in schema]
            counts=[f'count(*)-count({c})' for c in columns]
            r=db.execute('select count(*),count(distinct ('+','.join(columns)+')),'+','.join(counts)+' from records').fetchone()
            tables['contracts']=dict(rows=r[0],columns=len(columns),duplicate_full_row_excess=r[0]-r[1],
                fields={col[0]:dict(type=col[1],missing=r[i+2]) for i,col in enumerate(schema)})
            result['coverage']=db.execute('select min(cast(deal_date as date)),max(cast(deal_date as date)),count(distinct region_code),count(*) filter(where monthly_rent=0) from records').fetchone()
    elif path.suffix=='.rds':
        df=pyreadr.read_r(path)[None]
        tables['transactions']=profile(df)
    elif path.suffix=='.zip':
        with zipfile.ZipFile(path) as z:
            for member in z.namelist():
                if member.endswith('/'):
                    continue
                if 'MetaData' in member:
                    with z.open(member) as f:rows=list(csv.reader(io.TextIOWrapper(f,'utf-8-sig')))
                    tables[member]=dict(role='multi-section codebook',physical_csv_records=len(rows),max_fields=max(map(len,rows)))
                    continue
                with z.open(member) as f:df=read_csv(f,encoding='latin1' if n=='foodaps.zip' else 'utf-8-sig')
                tables[member]=profile(df)
                if n=='statcan.zip':
                    result['cities']={}
                    for city in ['Vancouver','Toronto']:
                        sub=df[df.GEO.str.startswith(city)&df.VALUE.ne('')];result['cities'][city]=[sorted(sub.GEO.unique()),sub.REF_DATE.min(),sub.REF_DATE.max(),len(sub)]
    elif path.suffix=='.xlsx':
        w=load_workbook(path,read_only=True,data_only=True)
        for s in w:
            if n=='abs_cpi.xlsx':
                if s.title=='Index':
                    tables[s.title]={'role':'series directory','sheet_rows':s.max_row,'sheet_columns':s.max_column}
                    continue
                rows=list(s.values)
                df=pd.DataFrame(rows[10:],columns=['time']+[f'{v} (column {i})' for i,v in enumerate(rows[9][1:],2)])
                df=df.loc[df.time.notna()]
                keep=[True]+[v is not None for v in rows[9][1:]]
                tables[s.title]=profile(df.loc[:,keep])
                for i,head in enumerate(rows[0]):
                    if str(head).strip() in {'Index Numbers ;  Rents ;  Sydney ;','Index Numbers ;  Rents ;  Melbourne ;'}:
                        valid=df.iloc[:,i].notna()
                        result.setdefault('rent_series',[]).append([head,rows[9][i],str(df.time[valid].min()),str(df.time[valid].max()),int(valid.sum())])
                continue
            if n=='japan_rents.xlsx':
                rows=[r for r in s.values if any(isinstance(c,(int,float)) for c in r[3:]) and any(isinstance(c,str) and re.search('[A-Za-z]',c) for c in r[2:4])]
                df=pd.DataFrame(rows).dropna(axis=1,how='all')
                df.columns=['Excel column '+str(i+1) for i in df.columns]
                tables[s.title]=profile(df)
                tables[s.title]['covered_requested_labels']=[label for label in ['Osaka-shi','Ku-area'] if any(label in row for row in rows)]
                continue
            if s.title in ['Glossary','Cover sheet','Contents','Notes'] or s.max_row==1:
                rows=[r for r in s.values if any(c is not None for c in r)]
                tables[s.title]=dict(role='documentation or empty sheet',nonempty_rows=len(rows),occupied_columns=len({i for r in rows for i,c in enumerate(r) if c is not None}))
                continue
            header=2 if n=='ons.xlsx' else 1 if n.startswith('dunnhumby') else 0
            df=pd.read_excel(path,sheet_name=s.title,header=header,engine='calamine',keep_default_na=False)
            df=df.loc[:,~df.columns.astype(str).str.startswith('Unnamed:')]
            df=df[df.iloc[:,0].ne('')]
            tables[s.title]=profile(df)
            if n=='greix.xlsx':
                nominal=df[(df.Inflation_adjusted==0)&df.Month.ne('')&df.AVG_PRICE_SQM.ne('')]
                result['cities']={}
                for city in ['Berlin','Frankfurt am Main','München']:
                    sub=nominal[nominal.City==city]
                    dates=pd.to_datetime(dict(year=sub.Year,month=sub.Month,day=1))
                    result['cities'][city]=[str(dates.min().date()),str(dates.max().date()),len(sub)]
            if n=='ons.xlsx':
                result['cities']={}
                for area in ['London','Manchester','Coventry','Birmingham','Lothian','Greater Glasgow']:
                    sub=df[(df['Area name']==area)&pd.to_numeric(df['Rental price'],errors='coerce').notna()]
                    if not sub.empty:result['cities'][area]=[str(sub['Area code'].iloc[0]),str(sub['Time period'].min()),str(sub['Time period'].max()),len(sub)]
        w.close()
    elif path.suffix=='.json':
        d=json.loads(path.read_text(encoding='utf-8'));dims=d['id']
        labels=[list(sorted(d['dimension'][k]['category']['index'],key=d['dimension'][k]['category']['index'].get)) for k in dims]
        rows=[[*[d['dimension'][k]['category']['label'][v] for k,v in zip(dims,key)],d['value'][str(i)]] for i,key in enumerate(itertools.product(*labels)) if str(i) in d['value']]
        df=pd.DataFrame(rows,columns=dims+['value'])
        tables['populated cells']=profile(df);result['unpopulated_cube_cells']=int(np.prod(d['size']))-len(rows)
        result['geo_periods']={k:[g.time.min(),g.time.max(),len(g)] for k,g in df.groupby('geo')}
    elif path.suffix=='.pdf':
        r=PdfReader(path);result['pages']=len(r.pages)
        if n.startswith('uppcl'):
            result['role']='FY 2020-21 tariff schedule, published regulatory document. Row and column counts do not apply to the document as a whole.'
        elif n.startswith('ppac'):
            rows=[];unparsed=[]
            for page in r.pages:
                for line in page.extract_text().splitlines():
                    if re.match(r'^\s*\d{1,2}-[A-Za-z]{3}-\d{2}\b',line):
                        v=line.split()
                        if len(v)==10 and v[0]==v[5]: rows.append([pd.to_datetime(v[0],format='%d-%b-%y'),*v[1:5],*v[6:]])
                        else:unparsed.append(line)
            df=pd.DataFrame(rows,columns=['date',*[fuel+' '+city for fuel in ['petrol','diesel'] for city in ['Delhi','Mumbai','Chennai','Kolkata']]])
            tables['paired dates']=profile(df);result['other_date_lines']=unparsed
        elif n.startswith('citylets'):
            for pg,city in [(4,'Edinburgh'),(5,'Glasgow')]:
                rows=[]
                for line in r.pages[pg].extract_text().splitlines():
                    m=re.fullmatch(r'(All|[1-4] bed) (₤|£)([0-9,]+) (.*)',line)
                    if m:
                        rows.append([m[1],int(m[3].replace(',','')),*m[4].split()])
                tables[city]=profile(pd.DataFrame(rows,columns=['beds','GBP per month','change 1y','change 5y','change 10y','days to let','days change','let within week','let within month']))
        elif n.startswith('world'):
            for pg in [25,27]:
                lines=r.pages[pg].extract_text().splitlines()
                records=[line.split() for line in lines if re.match(r'^\d+\. ',line)]
                tables[f'page {pg+1}']=dict(city_rows=len(records),source_columns=10,duplicate_rows=len(records)-len({tuple(row) for row in records}),years=[2012,2020,2025],cities=[c for c in CITIES if any(' '+{'São Paulo':'Sao Paulo','Bengaluru':'Bangalore'}.get(c,c)+' ' in ' '.join(row)+' ' for row in records)])
        else:
            lines=r.pages[4].extract_text().splitlines()
            rows=[re.match(r'^([A-Za-z ]+?)\s+((?:[-+]?\d+(?:\.\d+)?%\s*){6})$',l.strip()) for l in lines]
            rows=[[m[1],*m[2].split()] for m in rows if m]
            tables['page 5 city overview']=profile(pd.DataFrame(rows,columns=['area','demand_qoq','supply_qoq','demand_yoy','supply_yoy','rent_qoq','rent_yoy']))
            result['areas']=[row[0] for row in rows]
            if n=='Rental_Index_JFM24.pdf' and sha=='567f8384bfcec45d1c5a413b990d6179115101da6aec75259909862802f3e66a':
                result['areas']=['Ahmedabad','Bengaluru','Chennai','Delhi','Greater Noida','Gurugram','Hyderabad','Kolkata','Mumbai','Navi Mumbai','Noida','Pune','Thane','India']
                tables['page 5 city overview']=dict(rows=14,columns=7,duplicate_full_row_excess=0,missing_cells=0,types=['city label','six percentage changes'],method='Visual count on the source page, matched by SHA-256')
    (DEST/(n+'.json')).write_text(json.dumps(result,indent=2,default=str,ensure_ascii=False)+'\n',encoding='utf-8')
    print(n,flush=True)

if __name__=='__main__':
    for path in sorted((ROOT/'data/raw').glob('*/*')):
        if path.name in ['.gitkeep','CC_LCL-FullData.csv','ceew.zip'] or path.suffix in ['.7z','.part']:continue
        if len(sys.argv)>1 and path.name not in sys.argv[1:]:continue
        inspect(path)


