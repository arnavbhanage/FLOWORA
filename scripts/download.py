"""Fetch public source files without replacing originals. Requires requests, Python 3.11+."""
import argparse
import concurrent.futures
import json
import os
import shutil
import tempfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads(Path(__file__).with_name("sources.json").read_text())

def fetch(key):
    path = ROOT / "data/raw" / key
    if path.exists():
        return "present " + key
    url = SOURCES[key]
    if key == "rent/hdb.csv":
        metadata = requests.get(url, timeout=60)
        metadata.raise_for_status()
        url = metadata.json()["data"]["url"]
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with requests.get(url, stream=True, timeout=(20, 120)) as response:
            response.raise_for_status()
            length = int(response.headers.get("Content-Length", 0))
            if shutil.disk_usage(path.parent).free < length + 3_000_000_000:
                raise OSError("Insufficient free disk space")
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, suffix=".part") as out:
                temp = Path(out.name)
                for chunk in response.iter_content(1024*1024):
                    out.write(chunk)
        with temp.open("rb") as f:
            head = f.read(512).lstrip()
        magic = {".pdf": b"%PDF", ".xlsx": b"PK", ".zip": b"PK", ".7z": b"7z", ".json": b"{", ".parquet": b"PAR1"}
        if not head or head.startswith(b"<") or not head.startswith(magic.get(path.suffix,b"")):
            raise ValueError("Unexpected file format")
        if length and not response.headers.get("Content-Encoding") and temp.stat().st_size != length:
            raise ValueError("Incomplete download")
        if key == "fuel/ppac_metros.csv":
            from ppac import extract
            extract(temp, path)
        else:
            os.link(temp, path)
        return "downloaded " + key
    finally:
        if temp:
            temp.unlink(missing_ok=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("keys", nargs="*", help="Optional paths from sources.json")
    args = parser.parse_args()
    errors = []
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        tasks = {pool.submit(fetch,k): k for k in args.keys or SOURCES}
        for task in concurrent.futures.as_completed(tasks):
            try:
                print(task.result(), flush=True)
            except Exception as exc:
                # Avoid logging ephemeral signed download URLs.
                errors.append(tasks[task])
                print("failed", tasks[task], type(exc).__name__, getattr(getattr(exc,"response",None),"status_code",None))
    raise SystemExit(bool(errors))
