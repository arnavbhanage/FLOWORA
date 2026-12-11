"""Acquire Part B publisher CSVs. Retain exact bytes and verify pinned snapshots."""

import csv
import hashlib
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
LOCK = ROOT / "docs/profiles/part-b-sources.csv"
ORA_FILE = "OpenRepairData_v0.3_aggregate_202607_eee.csv"
ORA_COMMIT = "d1b2ab5a7b05c96645f5d4afec7951fc912639e1"
SOURCES = {
    "automotive/cincinnati_work_orders.csv": (
        "https://data.cincinnati-oh.gov/api/views/2a8x-bxjm/rows.csv?accessType=DOWNLOAD", None
    ),
    f"appliance/{ORA_FILE}": (
        f"https://media.githubusercontent.com/media/openrepair/data/{ORA_COMMIT}/{ORA_FILE}", None
    ),
}
for year, version in [(2019, "1.1"), (2021, "1.0"), (2023, "1.1")]:
    archive = f"AHS%20{year}%20National%20PUF%20v{version}%20CSV.zip"
    SOURCES[f"household/ahs_{year}/household.csv"] = (
        f"https://www2.census.gov/programs-surveys/ahs/{year}/{archive}", "household.csv"
    )


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def download():
    RAW.mkdir(parents=True, exist_ok=True)
    checks = {}
    if LOCK.exists():
        with LOCK.open(newline="", encoding="utf-8") as f:
            checks = {row["path"]: row["sha256"] for row in csv.DictReader(f)}
    checks[f"appliance/{ORA_FILE}"] = "c1362071b53405619e1fa89f8a0b6d0c6ebdfec71b6002e3458223654a29a157"
    rows = []
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1,
                      status_forcelist=[429, 500, 502, 503, 504])))
        for relative, (url, member) in SOURCES.items():
            path = RAW / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                if shutil.disk_usage(path.parent).free < 2 * 1024**3:
                    raise OSError("Part B acquisition needs 2 GiB free for the next source.")
                with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                    payload = Path(tmp) / "payload"
                    with session.get(url, stream=True, timeout=(20, 120)) as r, payload.open("wb") as f:
                        r.raise_for_status()
                        for chunk in r.iter_content(1024 * 1024):
                            f.write(chunk)
                    if member:
                        with ZipFile(payload) as archive:
                            name, = [n for n in archive.namelist() if Path(n).name.lower() == member]
                            with archive.open(name) as src, (Path(tmp) / "member").open("wb") as dst:
                                shutil.copyfileobj(src, dst)
                        payload = Path(tmp) / "member"
                    checksum = digest(payload)
                    if relative in checks and checksum != checks[relative]:
                        raise ValueError(f"Publisher snapshot changed for {relative}. Review before replacing.")
                    payload.rename(path)
            checksum = digest(path)
            if relative in checks and checksum != checks[relative]:
                raise ValueError(f"Existing raw file differs from snapshot: {path}")
            rows.append((relative, url, member or "", path.stat().st_size, checksum))
            print(relative, path.stat().st_size, flush=True)
    if not LOCK.exists():
        with LOCK.open("x", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["path", "url", "archive_member", "bytes", "sha256"])
            writer.writerows(rows)


if __name__ == "__main__":
    download()
