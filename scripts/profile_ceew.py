"""Profile CEEW source members independently, retaining publisher aggregation levels."""
import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

import duckdb

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'data/raw/electricity/ceew.zip'
with path.open('rb') as f:
    result=dict(path=path.relative_to(ROOT).as_posix(),bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest(),tables={})
meters=set()
with tempfile.TemporaryDirectory(dir=ROOT/'data/interim') as tmp, zipfile.ZipFile(path) as z:
    db=duckdb.connect(config={'threads':2,'memory_limit':'2GB','temp_directory':tmp})
    for member in z.infolist():
        if not member.filename.endswith('.csv'):
            result['readme']=dict(member=member.filename,bytes=member.file_size)
            continue
        local=Path(tmp,'source.csv')
        if shutil.disk_usage(tmp).free < member.file_size+3_000_000_000:
            raise OSError('Insufficient scratch space')
        with z.open(member) as src,local.open('wb') as dest:
            shutil.copyfileobj(src,dest,1024*1024)
        db.execute("create or replace table readings as select * from read_csv(?,header=true,all_varchar=true)",[str(local)])
        cols=[r[0] for r in db.execute('describe readings').fetchall()]
        date='x_Timestamp' if 'x_Timestamp' in cols else 'Date'
        quoted=['"'+c+'"' for c in cols]
        ids={r[0] for r in db.execute('select distinct meter from readings where meter is not null').fetchall()}
        clauses=[f"count(*) filter(where {q} is null or lower(trim({q})) in ('','nan','na','null'))" for q in quoted]
        sql=f"select count(*),count(distinct ({','.join(quoted)})),count(distinct (meter,{date})),min(cast({date} as timestamp)),max(cast({date} as timestamp)),{','.join(clauses)} from readings"
        r=db.execute(sql).fetchone()
        typed=db.execute("describe select * from read_csv(?,header=true,sample_size=-1)",[str(local)]).fetchall()
        with local.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        result['tables'][member.filename]=dict(rows=r[0],columns=len(cols),bytes=member.file_size,sha256=digest,duplicate_full_row_excess=r[0]-r[1],duplicate_meter_time_excess=r[0]-r[2],start=str(r[3]),end=str(r[4]),meters=len(ids),fields={c:dict(missing=r[i+5],type=typed[i][1]) for i,c in enumerate(cols)})
        if date=='x_Timestamp':meters.update(ids)
        local.unlink()
    db.close()
result['distinct_interval_meters']=len(meters)
(ROOT/'docs/profiles/ceew.zip.json').write_text(json.dumps(result,indent=2)+'\n')
