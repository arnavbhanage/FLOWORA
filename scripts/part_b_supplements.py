"""Acquire and prepare independent maintenance research samples and contextual prices."""

import hashlib
import io
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
import requests

from download_part_b import ROOT

GM = ("https://huggingface.co/datasets/Growing-Moss-Data/automotive-service-intelligence-sample/"
      "resolve/acf540b5438edfec69f71bdae1ddcc5e753302d7/")
ONS = ("https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/personalandhouseholdfinances/"
       "expenditure/datasets/familyspendingworkbook3expenditurebyregion/")
SAMSUNG = "https://www.samsung.com/in/support/out-of-warranty-repair-charges/"
OUT = ROOT / "data/processed"
PROFILE = ROOT / "artifacts/metrics/part_b/supplements_quality.json"


def fetch(url):
    response = requests.get(url, timeout=(15, 90))
    response.raise_for_status()
    return response.content


def profile(data):
    return {"rows": len(data), "columns": len(data.columns), "nulls": data.isna().sum().to_dict(),
            "excess_identical_rows": int(data.duplicated().sum()), "types": data.dtypes.astype(str).to_dict()}


def save(data, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        data.to_csv(tmp, index=False)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    return {**profile(data), "bytes": path.stat().st_size}


def retail(audit):
    frames = {}
    manifest = pd.read_csv(ROOT / "docs/profiles/part-b-supplement-sources.csv").set_index("source_or_raw_path")
    for table, key in [("invoices","invoice_id"), ("vehicles","vehicle_id"), ("service_history","service_id")]:
        filename = f"sample_{table}.csv"
        path = ROOT / "data/raw/automotive/growing_moss" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        b = path.read_bytes() if path.exists() else fetch(GM + filename)
        checksum = hashlib.sha256(b).hexdigest()
        if checksum != manifest.at["automotive/growing_moss/" + filename, "sha256"]:
            raise ValueError(f"Retail sample differs from the inspected snapshot: {filename}")
        data = pd.read_csv(io.BytesIO(b), dtype={"vehicle_id":"string","invoice_id":"string","service_id":"string"})
        if data.empty or data[key].isna().any() or data[key].duplicated().any():
            raise ValueError(f"Invalid {table} key")
        if not path.exists():
            with path.open("xb") as f:
                f.write(b)
        audit[filename] = {**profile(data), "bytes":len(b), "url":GM+filename,
                           "sha256":checksum, "vehicles":int(data.vehicle_id.nunique())}
        frames[table] = data
    inv, cars, lines = (frames[k] for k in ["invoices","vehicles","service_history"])
    check = lines.merge(inv[["invoice_id","vehicle_id"]], on=["invoice_id","vehicle_id"], how="left",
                        validate="many_to_one", indicator=True)
    if not check["_merge"].eq("both").all():
        raise ValueError("Service line does not match its invoice and vehicle")
    inv = inv.merge(cars[["vehicle_id","vehicle_year"]], on="vehicle_id", how="left",
                    validate="many_to_one", indicator=True)
    if not inv["_merge"].eq("both").all():
        raise ValueError("Unknown vehicle on invoice")
    inv["invoice_date"] = pd.to_datetime(inv.invoice_date, format="%m/%d/%Y %I:%M:%S %p")
    for col in ["invoice_gross_sales","invoice_net_sales","invoice_parts_amount","invoice_labor_amount",
                "vehicle_mileage","vehicle_year"]:
        inv[col] = pd.to_numeric(inv[col],errors="raise")
    fields = ["invoice_id","vehicle_id","invoice_date","vehicle_year","vehicle_mileage","fleet_flag",
              "invoice_gross_sales","invoice_net_sales","invoice_parts_amount","invoice_labor_amount"]
    audit["retail_invoices"] = save(inv[fields],OUT/"automotive/retail_invoices.csv")


def london(audit):
    rows = []
    manifest = pd.read_csv(ROOT / "docs/profiles/part-b-supplement-sources.csv").set_index("source_or_raw_path")
    for year in [2019,2022,2025]:
        resource = ("fye2001tofye2019/familyspendingworkbook3expenditurebyregion.xlsx"
                    if year == 2019 else f"fye{year}/workbook3expenditurebyregion.xlsx")
        b = fetch(ONS+resource)
        if hashlib.sha256(b).hexdigest() != manifest.at[f"ONS_{year}", "sha256"]:
            raise ValueError(f"Review the revised ONS {year} workbook before using it")
        sheet = pd.read_excel(io.BytesIO(b),sheet_name="A35",header=None)
        col, = sheet.columns[sheet.eq("London").any()]
        sample, = sheet.loc[sheet[0].eq("Total number of households in sample (over 3 years)"),col]
        for label in ["Maintenance and repair of dwelling","Repairs and servicing","Household appliances"]:
            value, = sheet.loc[sheet.eq(label).any(axis=1),col]
            rows.append([year, str(sheet.iloc[2,0]), label, int(str(sample).replace(",","")),
                         float(value)])
        audit[f"ONS_{year}"] = {"url":ONS+resource,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),
                               "parsed_A35_grid":list(sheet.shape)}
    frame = pd.DataFrame(rows,columns=["ending_year","reference_window","category","sample_households",
                                       "mean_gbp_per_household_week"])
    audit["london"] = save(frame,OUT/"household/ons_london_expenditure.csv")


def appliance_prices(audit):
    page = fetch(SAMSUNG).decode("utf-8")
    rows = []
    for name, charges in re.findall(r"\{ name: '(Washing Machine[^']+)'[^\n]*?charges: \[([^\]]+)\]", page):
        price, = re.findall(r'\{s:"Repair charges",p:"(\d+)"\}', charges)
        rows.append((name,int(price)))
    if len(set(name for name, _ in rows)) != 3 or len(rows) != 3:
        raise ValueError("Samsung price schedule changed, review the current service classes")
    frame = pd.DataFrame(rows,columns=["washer_class","advertised_repair_charge_inr"])
    frame["retrieved_utc"] = pd.Timestamp.now(tz="UTC").date().isoformat()
    audit["india_washer_quotes"] = {**save(frame,OUT/"appliance/samsung_india_quotes.csv"), "url":SAMSUNG}


if __name__ == "__main__":
    audit = {}
    retail(audit)
    london(audit)
    appliance_prices(audit)
    PROFILE.parent.mkdir(parents=True,exist_ok=True)
    PROFILE.write_text(json.dumps(audit,indent=2),encoding="utf-8")
