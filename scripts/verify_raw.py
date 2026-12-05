"""Verify raw-file SHA-256 and byte counts against the checked inspection reports."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
specs = {}
for profile in (ROOT / 'docs/profiles').glob('*.json'):
    record = json.loads(profile.read_text(encoding='utf-8'))
    specs[ROOT / record['path']] = record
london = json.loads((ROOT / 'docs/london-profile.json').read_text())
specs[ROOT / 'data/raw/electricity' / london['file']] = london
ved = json.loads((ROOT / 'docs/ved-profile.json').read_text())
for name, record in ved.items():
    if isinstance(record, dict):
        specs[ROOT / 'data/raw/fuel' / name] = record
files = {p for p in (ROOT/'data/raw').rglob('*') if p.is_file() and p.name!='.gitkeep'}
if files != set(specs):
    raise SystemExit(f'Inventory differs: {files.symmetric_difference(specs)}')
for path, record in specs.items():
    if path.stat().st_size != record['bytes']:
        raise SystemExit(f'Size mismatch: {path.name}')
    with path.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest() != record['sha256']:
            raise SystemExit(f'SHA-256 mismatch: {path.name}')
print(f'Verified {len(files)} files, {sum(p.stat().st_size for p in files):,} bytes.')
