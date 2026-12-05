"""Check the local LCL CSV against the public ZIP member header without a second 8 GB copy."""
import struct
import zlib
from pathlib import Path

import requests

url = 'https://data.london.gov.uk/download/vqm0d/3527bf39-d93e-4071-8451-df2ade1ea4f2/LCL-FullData.zip'
with requests.get(url, stream=True, timeout=60) as r:
    r.raise_for_status()
    raw = r.raw
    signature,version,flags,method,mtime,mdate,crc,size,unpacked,n,e = struct.unpack('<I5H3I2H',raw.read(30))
    assert signature==0x04034B50 and not flags&8
    name = raw.read(n).decode('utf-8')
    extra = raw.read(e)
    if unpacked==0xffffffff:
        field,length,unpacked=struct.unpack_from('<HHQ',extra)
        assert field==1 and length>=8
path = Path(__file__).resolve().parents[1]/'data/raw/electricity/CC_LCL-FullData.csv'
assert name==path.name
checksum=0
with path.open('rb') as f:
    for chunk in iter(lambda:f.read(4*1024*1024),b''):
        checksum=zlib.crc32(chunk,checksum)
print(f'Archive {name} {unpacked} bytes CRC32 {crc:08x}; local {path.stat().st_size} bytes CRC32 {checksum:08x}')
if crc!=checksum or unpacked!=path.stat().st_size:
    raise SystemExit('Mismatch')
