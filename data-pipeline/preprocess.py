"""
Offline data pipeline: archive/names.csv -> web/public/data/

Produces:
  manifest.json          - available (country, type) buckets with counts
  shards/<CC>__<type>.json.gz  - curated name lists, lazy-loaded by the web app

Run from the project root:
  python data-pipeline/preprocess.py

Options (edit constants below or pass CLI args):
  --cap       Max names per (country, type) bucket  [default: 3000]
  --min       Min names to include a bucket         [default: 20]
  --out       Output directory                      [default: web/public/data]
  --input     Input CSV path                        [default: archive/names.csv]
"""

import argparse
import gzip
import json
import os
import re
import time
from pathlib import Path
from collections import defaultdict

import pandas as pd
import pycountry

from feature_map import get_place_type, DISPLAYABLE_TYPES

DISPLAYABLE_SET = set(DISPLAYABLE_TYPES)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_STRIP_RE = re.compile(r"[^A-Za-z '\-]")   # keep letters, space, apostrophe, hyphen
# Matches a capital letter preceded by a letter or digit (i.e. mid-word capital)
_MIDWORD_CAP_RE = re.compile(r'(?<=[a-zA-Z0-9])([A-Z])')


def normalize_name(name: str) -> str:
    """Normalize whitespace, mark mid-word capitals with underscore, then lowercase.

    Examples:
        'Rishon LeZion'  -> 'rishon le_zion'
        'IJsselmeer'     -> 'i_jsselmeer'
        'O\\'Brien'      -> "o'brien"   (apostrophe is a word boundary, no underscore)
        'Al-Qahirah'     -> 'al-qahirah' (hyphen is a word boundary, no underscore)
    """
    name = " ".join(name.strip().split())
    name = _MIDWORD_CAP_RE.sub(r'_\1', name)
    return name.lower()


def shard_key(country_code: str, place_type: str) -> str:
    safe_type = place_type.replace("/", "_").replace(" ", "_")
    return f"{country_code}__{safe_type}"


def country_name(cc: str) -> str:
    try:
        return pycountry.countries.get(alpha_2=cc).name
    except Exception:
        return cc


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(input_path: Path, output_dir: Path, cap: int, min_count: int) -> None:
    shards_dir = output_dir / "shards"
    shards_dir.mkdir(parents=True, exist_ok=True)

    print(f"Reading {input_path} ...")
    t0 = time.time()

    # Accumulate per-(country, type) buckets using chunked reading (254 MB CSV)
    buckets: dict[str, set[str]] = defaultdict(set)

    chunk_size = 200_000
    total_rows = 0
    for chunk in pd.read_csv(
        input_path,
        usecols=["asciiname", "feature class", "feature code", "country code"],
        dtype=str,
        chunksize=chunk_size,
        na_filter=False,
    ):
        total_rows += len(chunk)
        for _, row in chunk.iterrows():
            name = row["asciiname"].strip()
            fc = row["feature class"].strip()
            fcode = row["feature code"].strip()
            cc = row["country code"].strip()

            if not name or not cc or len(cc) != 2:
                continue

            place_type = get_place_type(fc, fcode)
            if place_type not in DISPLAYABLE_SET:
                continue

            normalized = normalize_name(name)
            if not normalized:
                continue

            key = shard_key(cc, place_type)
            # Deduplicate by keeping a set; cap enforced at write time
            buckets[key].add(normalized)

        if total_rows % 1_000_000 < chunk_size:
            elapsed = time.time() - t0
            print(f"  {total_rows:,} rows processed ({elapsed:.1f}s)...")

    print(f"Done reading {total_rows:,} rows in {time.time()-t0:.1f}s. Writing shards...")

    # Build manifest entries and write shards
    manifest_countries: dict[str, dict] = {}   # cc -> {name, types: {type -> count}}

    written = 0
    skipped = 0
    for key, name_set in buckets.items():
        cc, place_type = key.split("__", 1)
        place_type_friendly = place_type.replace("_", " ").replace("/", "/")

        names_list = sorted(name_set)[:cap]   # deterministic ordering, capped
        if len(names_list) < min_count:
            skipped += 1
            continue

        # Write gzipped shard
        shard_path = shards_dir / f"{key}.json.gz"
        payload = json.dumps(names_list, ensure_ascii=False)
        with gzip.open(shard_path, "wt", encoding="utf-8") as f:
            f.write(payload)

        # Register in manifest
        if cc not in manifest_countries:
            manifest_countries[cc] = {
                "code": cc,
                "name": country_name(cc),
                "types": {},
            }
        friendly_type = place_type.replace("_", "/") if "/" not in place_type else place_type
        # Restore the original friendly type name (shard_key replaced / with _)
        for dt in DISPLAYABLE_TYPES:
            safe = dt.replace("/", "_").replace(" ", "_")
            if safe == place_type:
                friendly_type = dt
                break

        manifest_countries[cc]["types"][friendly_type] = len(names_list)
        written += 1

    # Sort countries by total name count descending (most data first = top of UI list)
    countries_sorted = sorted(
        manifest_countries.values(),
        key=lambda c: sum(c["types"].values()),
        reverse=True,
    )

    manifest = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cap_per_bucket": cap,
        "place_types": DISPLAYABLE_TYPES,
        "countries": countries_sorted,
    }

    manifest_path = output_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, separators=(",", ":"))

    total_elapsed = time.time() - t0
    print(f"\nDone in {total_elapsed:.1f}s")
    print(f"  Shards written : {written}")
    print(f"  Buckets skipped (< {min_count} names): {skipped}")
    print(f"  Countries in manifest: {len(countries_sorted)}")
    print(f"  Manifest: {manifest_path}")
    print(f"  Shards dir: {shards_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Preprocess GeoNames CSV into web shards")
    parser.add_argument("--cap",   type=int, default=30000000,                    help="Max names per bucket")
    parser.add_argument("--min",   type=int, default=20,                      help="Min names to include bucket")
    parser.add_argument("--out",   type=Path, default=Path("web/public/data"), help="Output directory")
    parser.add_argument("--input", type=Path, default=Path("archive/names.csv"), help="Input CSV")
    args = parser.parse_args()

    main(args.input, args.out, args.cap, args.min)
