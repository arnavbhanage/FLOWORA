"""Restore the original CSV from the official Deflate64 ZIP on a new checkout."""
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

import requests
import zipfile_deflate64

ROOT = Path(__file__).resolve().parents[1]
target = ROOT/'data/raw/electricity/CC_LCL-FullData.csv'
url = 'https://data.london.gov.uk/download/vqm0d/3527bf39-d93e-4071-8451-df2ade1ea4f2/LCL-FullData.zip'
record = json.loads((ROOT/'docs/london-profile.json').read_text())
if target.exists():
    raise SystemExit('Original already present. Run verify_raw.py to check it.')
target.parent.mkdir(parents=True,exist_ok=True)
if shutil.disk_usage(target.parent).free < record['bytes']+4_000_000_000:
    raise SystemExit('Insufficient free space for source archive and CSV.')
with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
    archive = Path(tmp)/'lcl.zip'
    with requests.get(url,stream=True,timeout=(30,120)) as r, archive.open('wb') as dest:
        r.raise_for_status()
        for chunk in r.iter_content(1024*1024):
            dest.write(chunk)
    raw = Path(tmp)/'original.csv'
    with zipfile_deflate64.ZipFile(archive) as z:
        if z.getinfo(target.name).file_size != record['bytes']:
            raise ValueError('Upstream snapshot size differs')
        with z.open(target.name) as src, raw.open('wb') as dest:
            shutil.copyfileobj(src,dest,1024*1024)
    with raw.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=record['sha256']:
            raise ValueError('Upstream snapshot hash differs')
    os.link(raw,target)
