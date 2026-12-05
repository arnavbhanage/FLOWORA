"""Exact lexical profile of the London source, partitioned by meter to bound RAM."""
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "data/raw/electricity/CC_LCL-FullData.csv"
if shutil.disk_usage(source.parent).free < 12_000_000_000:
    raise SystemExit("12 GB free required for temporary partitions")
with tempfile.TemporaryDirectory(dir=ROOT / "data/interim") as work:
    db = duckdb.connect(config={"threads": 3, "memory_limit": "2GB", "temp_directory": work})
    table = "read_csv(?, header=true, all_varchar=true, sample_size=2048)"
    cols = [x[0] for x in db.execute(f"select * from {table} limit 0", [str(source)]).description]
    dest = Path(work, "parts").as_posix().replace("'", "''")
    db.execute(f"""copy (select *, hash(LCLid)%64 as bucket from {table})
                   to '{dest}' (format parquet, partition_by(bucket))""", [str(source)])
    counts = [0]*10
    start = end = None
    tariffs = set()
    for part in Path(work, "parts").iterdir():
        db.read_parquet(str(part / "*.parquet"), hive_partitioning=False).create_view("p", replace=True)
        idcol, tariff, dt, value = ['"'+c+'"' for c in cols]
        missing = [f"count(*) filter(where {c} is null or lower(trim({c})) in ('','null','na','n/a','nan'))" for c in (idcol,tariff,dt,value)]
        row = db.execute(f"""select count(*),count(distinct {idcol}), count(*)-count(distinct ({idcol},{dt})),
          count(*)-count(distinct ({idcol},{tariff},{dt},{value})), {','.join(missing)},
          count(*) filter(where try_cast({dt} as timestamp) is null),
          count(*) filter(where try_cast({value} as double) is null),min({dt}),max({dt}) from p""").fetchone()
        counts = [a+b for a,b in zip(counts,row[:10])]
        start=min(start or row[10],row[10]);end=max(end or row[11],row[11])
        tariffs.update(r[0] for r in db.execute(f"select distinct {tariff} from p").fetchall())
with source.open('rb') as f:
    digest=hashlib.file_digest(f,'sha256').hexdigest()
result=dict(file=source.name, bytes=source.stat().st_size,sha256=digest,rows=counts[0],columns=cols,
 types=['identifier','category','timestamp','decimal kWh or Null sentinel'],meters=counts[1],
 duplicate_meter_timestamp_excess=counts[2],duplicate_full_row_excess=counts[3],missing=dict(zip(cols,counts[4:8])),
 unparseable_including_missing=dict(timestamp=counts[8],kWh=counts[9]),start=start,end=end,tariffs=sorted(tariffs))
(ROOT/'docs/london-profile.json').write_text(json.dumps(result,indent=2)+'\n')
