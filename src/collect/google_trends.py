"""
Collect Google Trends data for fitness keywords across target EMEA countries.
No API key required — uses pytrends (unofficial Google Trends API wrapper).
"""

import time
import json
from pathlib import Path

import pandas as pd
import yaml
from pytrends.request import TrendReq
from tqdm import tqdm

RAW_DIR = Path(__file__).parents[2] / "data" / "raw"
CONFIG_PATH = Path(__file__).parents[2] / "config" / "config.yaml"


def load_config() -> dict:
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)


def build_client() -> TrendReq:
    return TrendReq(
        hl="en-US",
        tz=120,
        timeout=(10, 35),
        retries=5,
        backoff_factor=2.5,
        requests_args={
            "headers": {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                ),
            }
        },
    )


def fetch_interest_over_time(pytrends: TrendReq, keywords: list, timeframe: str, geo: str = "") -> pd.DataFrame:
    """Return interest-over-time DataFrame for up to 5 keywords."""
    pytrends.build_payload(keywords, timeframe=timeframe, geo=geo)
    df = pytrends.interest_over_time()
    if not df.empty and "isPartial" in df.columns:
        df = df.drop(columns=["isPartial"])
    return df


def fetch_regional_interest(pytrends: TrendReq, keyword: str, timeframe: str, geo: str = "") -> pd.DataFrame:
    """Return interest-by-region for a single keyword."""
    pytrends.build_payload([keyword], timeframe=timeframe, geo=geo)
    return pytrends.interest_by_region(resolution="COUNTRY", inc_low_vol=True, inc_geo_code=True)


def fetch_related_queries(pytrends: TrendReq, keyword: str, timeframe: str, geo: str = "") -> dict:
    """Return top + rising related queries for a single keyword."""
    pytrends.build_payload([keyword], timeframe=timeframe, geo=geo)
    result = pytrends.related_queries()
    return result.get(keyword, {})


def run(save: bool = True) -> dict:
    cfg = load_config()
    keywords = cfg["trends"]["keywords"]
    timeframe = cfg["trends"]["timeframe"]
    geo_codes = cfg["regions"]["geo_codes"]
    pytrends = build_client()

    results = {
        "interest_over_time": {},
        "regional_interest": {},
        "related_queries": {},
    }

    # --- 1. Global interest-over-time for all target countries combined ---
    print("\n[Google Trends] Fetching global interest-over-time...")
    # pytrends accepts max 5 keywords per call; sleep generously to avoid 429
    for i in range(0, len(keywords), 5):
        batch = keywords[i : i + 5]
        try:
            df = fetch_interest_over_time(pytrends, batch, timeframe)
            if not df.empty:
                results["interest_over_time"][f"batch_{i}"] = df.reset_index().to_dict(orient="records")
        except Exception as e:
            print(f"  Warning: global batch {i} failed — {e}")
        time.sleep(8)

    # --- 2. Per-country interest-over-time ---
    print("\n[Google Trends] Fetching per-country interest-over-time...")
    for country, geo in tqdm(geo_codes.items()):
        try:
            df = fetch_interest_over_time(pytrends, keywords[:5], timeframe, geo=geo)
            if not df.empty:
                results["interest_over_time"][country] = df.reset_index().to_dict(orient="records")
        except Exception as e:
            print(f"  Warning: {country} failed — {e}")
        time.sleep(8)

    # --- 3. Regional breakdown for primary keyword ---
    print("\n[Google Trends] Fetching regional interest for primary keywords...")
    for kw in tqdm(keywords[:3]):
        try:
            df = fetch_regional_interest(pytrends, kw, timeframe)
            if not df.empty:
                results["regional_interest"][kw] = df.reset_index().to_dict(orient="records")
        except Exception as e:
            print(f"  Warning: '{kw}' regional failed — {e}")
        time.sleep(8)

    # --- 4. Related queries for primary keyword ---
    print("\n[Google Trends] Fetching related queries...")
    for kw in tqdm(keywords[:3]):
        try:
            rq = fetch_related_queries(pytrends, kw, timeframe)
            serialized = {}
            for k, df in rq.items():
                if isinstance(df, pd.DataFrame):
                    serialized[k] = df.to_dict(orient="records")
            results["related_queries"][kw] = serialized
        except Exception as e:
            print(f"  Warning: '{kw}' related queries failed — {e}")
        time.sleep(8)

    if save:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        out = RAW_DIR / "google_trends_raw.json"
        with open(out, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, default=str, indent=2)
        print(f"\n[Google Trends] Saved -> {out}")

    return results


if __name__ == "__main__":
    run()
