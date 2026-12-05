"""Inspect the two VED archives one weekly CSV at a time (no GPS rows exported)."""
import hashlib
import json
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import py7zr

ROOT = Path(__file__).resolve().parents[1]
out = {}
vehicles = set()
for archive in sorted((ROOT/'data/raw/fuel').glob('*.7z')):
    tables = []
    with tempfile.TemporaryDirectory(dir=ROOT/'data/interim') as tmp, py7zr.SevenZipFile(archive) as z:
        members = [m for m in z.getnames() if m.endswith('.csv')]
        if any(Path(m).name != m for m in members):
            raise ValueError("Unexpected archive layout")
        if shutil.disk_usage(tmp).free < sum(m.uncompressed for m in z.list())+3_000_000_000:
            raise OSError("Insufficient free space")
        z.extract(path=tmp,targets=members)
        for name in members:
            file = Path(tmp, name)
            df = pd.read_csv(file, low_memory=False)
            cols = df.columns.tolist()
            missing = df.isna().sum().to_dict()
            if not all(pd.api.types.is_numeric_dtype(df[c]) for c in cols):
                raise ValueError(f"Unexpected non-numeric VED field in {name}")
            vehicles.update(df.VehId.unique())
            start = pd.Timestamp(2017,11,1) + pd.to_timedelta(df.DayNum-1, unit='D')
            times = start + pd.to_timedelta(df['Timestamp(ms)'], unit='ms')
            tables.append(dict(member=name, bytes=file.stat().st_size, rows=len(df),
                columns=len(cols), full_row_duplicates=int(df.duplicated().sum()),
                duplicate_vehicle_trip_offset=int(df.duplicated(['VehId','Trip','Timestamp(ms)']).sum()),
                time_range=[str(times.min()),str(times.max())], vehicles=int(df.VehId.nunique()),
                types={c:str(df[c].dtype) for c in cols}, missing=missing))
            file.unlink()
    with archive.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
    out[archive.name]=dict(bytes=archive.stat().st_size,sha256=sha,tables=tables)
out['distinct_vehicles_both_archives']=len(vehicles)
(ROOT/'docs/ved-profile.json').write_text(json.dumps(out,indent=2)+'\n')

