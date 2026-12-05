"""Local, source-specific preprocessing entry point."""
import argparse
import json
import sys
import time
import tomllib
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from flowora.data_engine import preprocess

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('categories', nargs='*', default=[])
    args = parser.parse_args()
    categories = args.categories or ['electricity', 'rent', 'groceries', 'fuel']
    with (ROOT / 'configs/preprocessing.toml').open('rb') as config:
        settings = tomllib.load(config)['preprocessing']
    for category in categories:
        if category not in {'electricity', 'rent', 'groceries', 'fuel'}:
            parser.error(f'Unknown category {category}')
        started = time.perf_counter()
        raw = ROOT / 'data/raw' / category
        out = ROOT / 'data/processed' / category
        scratch = ROOT / 'data/interim' / category
        for folder in (out, scratch):
            folder.mkdir(parents=True, exist_ok=True)
        with duckdb.connect(config={**settings,
                                    'temp_directory': str(scratch)}) as db:
            report = getattr(preprocess, category)(db, raw, out)
        report['elapsed_seconds'] = round(time.perf_counter() - started, 2)
        (ROOT / 'docs' / f'preprocessing-{category}.json').write_text(
            json.dumps(report, indent=2, default=str) + '\n')
        print(category, report['elapsed_seconds'], 'seconds', flush=True)
