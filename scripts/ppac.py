"""Extract the pinned PPAC metro price table. Requires pypdf and pdftotext on PATH."""
import csv
import hashlib
import os
import re
import subprocess
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

from pypdf import PdfReader

SOURCE_SHA = "854837cf6195c3602b1e027f5fbc710905a2b9eb0d21819f6536fa23c44e6481"
CITIES = ("Delhi", "Mumbai", "Chennai", "Kolkata")
FIELDS = ("date", "city", "fuel_type", "inr_per_litre")
DATE = r"\d{1,2}-[A-Za-z]{3}-\d{2}"
PRICE = r"\d+\.\d{2}"

def extract(source, destination):
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("Unexpected PPAC edition")
    pages = PdfReader(source).pages
    layout = subprocess.check_output(["pdftotext", "-layout", str(source), "-"]).decode("utf-8")
    if " ".join(CITIES * 2) not in " ".join(layout.split()):
        raise ValueError("Unexpected city order")
    dates = {}
    for page in pages:
        for line in page.extract_text().splitlines():
            parts = line.split()
            if len(parts) != 10 or not re.fullmatch(DATE, parts[0]):
                continue
            if parts[0] != parts[5]:
                raise ValueError("Fuel dates differ")
            day = datetime.strptime(parts[0], "%d-%b-%y").date()
            prices = parts[1:5] + parts[6:]
            if day in dates or not all(re.fullmatch(PRICE, p) for p in prices):
                raise ValueError("Invalid price row")
            dates[day] = prices
    start, end = date(2017,6,16), date(2026,12,4)
    if set(dates) != {start+timedelta(days=i) for i in range((end-start).days+1)}:
        raise ValueError("Incomplete calendar")
    # Independent layout extraction checks both dated blocks and all eight columns.
    expected = {}
    pattern = rf"^\s*({DATE})\s+" + r"\s+".join([f"({PRICE})"]*4+[f"({DATE})"]+[f"({PRICE})"]*4) + r"\s*$"
    for line in layout.splitlines():
        m = re.fullmatch(pattern, line)
        if m:
            cells = m.groups()
            if cells[0] != cells[5]:
                raise ValueError("Layout date mismatch")
            day = datetime.strptime(cells[0], "%d-%b-%y").date()
            expected[day] = list(cells[1:5]+cells[6:])
    if dates != expected:
        raise ValueError("PDF parsers disagree")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staged = Path(tmp)/"prices.csv"
        with staged.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(FIELDS)
            for day, prices in sorted(dates.items()):
                for i, price in enumerate(prices):
                    writer.writerow((day.isoformat(), CITIES[i%4], ("petrol","diesel")[i//4],price))
        with staged.open(newline="") as f:
            reader = csv.DictReader(f)
            remaining = {(day.isoformat(),city,fuel): row[i] for day,row in expected.items()
                         for i,(fuel,city) in enumerate((fuel,city) for fuel in ("petrol","diesel") for city in CITIES)}
            for r in reader:
                if remaining.pop(tuple(r[k] for k in FIELDS[:3])) != r[FIELDS[3]]:
                    raise ValueError("CSV price mismatch")
            if remaining:
                raise ValueError("CSV missing records")
        os.link(staged,destination)
