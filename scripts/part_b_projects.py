"""Download and inspect public AHS home-improvement project files."""

import hashlib
import json
import shutil
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests
from preprocess_part_b import METROS

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/household"
OUT = ROOT / "data/processed/household/ahs_projects.csv"
PROFILE = ROOT / "artifacts/metrics/part_b/projects_quality.json"
VERSIONS = {2019: "1.1", 2021: "1.0", 2023: "1.1"}
HASHES = {2019: "c84ad6f26863971d03a24d00b3d2ebd110bc243d4a47fffc8078e6c276bdcf8e",
          2021: "e6056d524ec300f751290cfc9d2e5654ff16bd6f028f4b66f27f487f0232be4d",
          2023: "9efda82d10024a78f53018a2daaef46b58c6e22911f236587973c92b2c13ed49"}


def acquire(year):
    path = RAW / f"ahs_{year}" / "project.csv"
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest() != HASHES[year]:
            raise ValueError(f"Unexpected project CSV for {year}")
        return path
    url = f"https://www2.census.gov/programs-surveys/ahs/{year}/AHS%20{year}%20National%20PUF%20v{VERSIONS[year]}%20CSV.zip"
    path.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(path.parent).free < 1024**3:
        raise OSError("At least 1 GiB of free space is required.")
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        archive = Path(directory) / "download"
        with requests.get(url, stream=True, timeout=(30, 180)) as response:
            response.raise_for_status()
            with archive.open("wb") as f:
                for chunk in response.iter_content(1024 * 1024):
                    f.write(chunk)
        with zipfile.ZipFile(archive) as z:
            name, = [n for n in z.namelist() if Path(n).name.lower() == "project.csv"]
            contents = z.read(name)
            if hashlib.sha256(contents).hexdigest() != HASHES[year]:
                raise ValueError(f"Publisher release differs from verified {year} snapshot")
            staged = Path(directory) / "project.csv"
            staged.write_bytes(contents)
            staged.rename(path)
    return path


def build():
    with ThreadPoolExecutor(max_workers=3) as pool:
        paths = list(pool.map(acquire, VERSIONS))
    frames, profile = [], []
    for year, path in zip(VERSIONS, paths):
        d = pd.read_csv(path, dtype=str)
        info = {"year": year, "rows": len(d), "columns": len(d.columns),
                "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "missing": d.isna().sum().to_dict(), "identical_rows": int(d.duplicated().sum()),
                "housing_units": int(d.CONTROL.nunique())}
        for col in d.select_dtypes('object'):
            d[col] = d[col].str.strip("'")
        d["survey_year"] = year
        d["cost_status"] = d.JOBCOST.map({"-6": "not applicable", "-9": "not reported"}).fillna("reported")
        d.loc[d.JOBCOST.isna(), "cost_status"] = "blank"
        d["cost_usd"] = pd.to_numeric(d.JOBCOST.where(d.cost_status.eq("reported")), errors="raise")
        d["housing_unit_id"] = d.CONTROL
        homes = pd.read_csv(path.with_name("household.csv"), dtype=str,
                            usecols=["CONTROL", "BLD", "OMB13CBSA", "INTSTATUS", "TENURE"])
        homes = homes.apply(lambda col: col.str.strip("'"))
        d = d.merge(homes, on="CONTROL", how="left", validate="many_to_one", indicator=True)
        if not d["_merge"].eq("both").all() or d.cost_usd.dropna().lt(0).any():
            raise ValueError(f"Invalid housing join or cost in {year}")
        d["metro"] = d.OMB13CBSA.map(METROS)
        d["completion_year"] = d.JOBCOMPYR.map({"1": year-2, "2": year-1, "3": year}).astype("Int64")
        d.loc[d.cost_usd.eq(999998), "cost_status"] = "top-coded"
        frames.append(d[["housing_unit_id", "survey_year", "JOBTYPE", "JOBDIY", "JOBCOMP",
                         "completion_year", "JOBWORKYR", "cost_usd", "cost_status", "JJOBCOST",
                         "metro", "BLD", "INTSTATUS", "TENURE"]])
        profile.append(info)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    combined = pd.concat(frames, ignore_index=True)
    combined.to_csv(OUT, index=False)
    PROFILE.parent.mkdir(parents=True, exist_ok=True)
    PROFILE.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    print(json.dumps(profile, indent=2))


if __name__ == "__main__":
    build()
