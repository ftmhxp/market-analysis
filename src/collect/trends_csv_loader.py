"""
Load manually-exported Google Trends CSVs and merge them into the same
format as google_trends_raw.json, so the analysis pipeline is data-source-agnostic.

HOW TO EXPORT MANUALLY:
  1. Go to https://trends.google.com/trends/explore
  2. Enter keyword(s), set region to the target country, timeframe 2023-01-01 to 2026-05-01
  3. Click the download icon (↓) on each chart
  4. Save files to  data/raw/trends_manual/
     Naming convention:  <keyword>_<GEO>.csv
     Examples:
       "personal trainer app_EG.csv"
       "fitness app_SA.csv"
       "personal trainer app_GLOBAL.csv"
"""

import json
import re
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).parents[2] / "data" / "raw"
MANUAL_DIR = RAW_DIR / "trends_manual"
OUT_PATH = RAW_DIR / "google_trends_raw.json"


def parse_trends_csv(path: Path) -> pd.DataFrame:
    """Parse the two-row-header CSV that Google Trends exports."""
    with open(path, encoding="utf-8-sig") as f:
        lines = f.readlines()
    # Skip the two header lines Google prepends
    data_start = next(i for i, l in enumerate(lines) if re.match(r"\d{4}-\d{2}", l.strip()[:7]))
    from io import StringIO
    df = pd.read_csv(StringIO("".join(lines[data_start - 1 :])))
    df.columns = [c.strip().split(":")[0].strip() for c in df.columns]
    df.rename(columns={df.columns[0]: "date"}, inplace=True)
    df["date"] = pd.to_datetime(df["date"])
    return df


def infer_key(filename: str) -> tuple[str, str]:
    """Return (keyword, geo) from filename like 'fitness app_EG.csv'."""
    stem = Path(filename).stem
    parts = stem.rsplit("_", 1)
    keyword = parts[0].replace("_", " ") if len(parts) == 2 else stem
    geo = parts[1] if len(parts) == 2 else "GLOBAL"
    return keyword, geo


def load_and_merge(save: bool = True) -> dict:
    if not MANUAL_DIR.exists():
        print(f"[Trends CSV] No manual directory at {MANUAL_DIR} — nothing to load.")
        return {}

    csvs = list(MANUAL_DIR.glob("*.csv"))
    if not csvs:
        print("[Trends CSV] No CSV files found in trends_manual/")
        return {}

    # Load existing API data if present
    merged: dict = {"interest_over_time": {}, "regional_interest": {}, "related_queries": {}}
    if OUT_PATH.exists():
        with open(OUT_PATH, encoding="utf-8") as f:
            merged = json.load(f)

    print(f"[Trends CSV] Loading {len(csvs)} CSV(s)...")
    for path in csvs:
        try:
            keyword, geo = infer_key(path.name)
            df = parse_trends_csv(path)
            key = f"{keyword} ({geo})"
            merged["interest_over_time"][key] = df.to_dict(orient="records")
            print(f"  Loaded: {path.name} -> {key} ({len(df)} rows)")
        except Exception as e:
            print(f"  Warning: {path.name} failed — {e}")

    if save:
        with open(OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, default=str, indent=2)
        print(f"[Trends CSV] Merged -> {OUT_PATH}")

    return merged


if __name__ == "__main__":
    load_and_merge()
