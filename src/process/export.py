"""
Export raw JSON data to CSVs in data/processed/.

Outputs:
  play_store_reviews.csv   — flattened Android reviews
  google_trends_interest.csv — time-series interest per country/keyword (long format)
  google_trends_regional.csv — regional interest per keyword
"""

import csv
import json
from pathlib import Path

RAW = Path(__file__).parents[2] / "data" / "raw"
OUT = Path(__file__).parents[2] / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)


def export_play_store_reviews():
    with open(RAW / "app_store_raw.json", encoding="utf-8") as f:
        data = json.load(f)

    rows = []
    for app_entry in data.get("android", []):
        for r in app_entry.get("reviews", []):
            rows.append({
                "app": r.get("_app"),
                "country": r.get("_country"),
                "review_id": r.get("reviewId"),
                "user": r.get("userName"),
                "rating": r.get("score"),
                "thumbs_up": r.get("thumbsUpCount"),
                "content": r.get("content"),
                "date": r.get("at"),
                "app_version": r.get("appVersion"),
                "has_reply": bool(r.get("replyContent")),
                "reply_date": r.get("repliedAt"),
            })

    path = OUT / "play_store_reviews.csv"
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    print(f"[Play Store] {len(rows)} reviews -> {path}")


def export_trends_interest():
    with open(RAW / "google_trends_raw.json", encoding="utf-8") as f:
        data = json.load(f)

    rows = []
    for country, series in data.get("interest_over_time", {}).items():
        for point in series:
            date = point["date"]
            for key, val in point.items():
                if key == "date":
                    continue
                rows.append({"country": country, "date": date, "keyword": key, "interest": val})

    path = OUT / "google_trends_interest.csv"
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["country", "date", "keyword", "interest"])
            writer.writeheader()
            writer.writerows(rows)
    print(f"[Trends interest] {len(rows)} rows -> {path}")


def export_trends_regional():
    with open(RAW / "google_trends_raw.json", encoding="utf-8") as f:
        data = json.load(f)

    rows = []
    for keyword, regions in data.get("regional_interest", {}).items():
        for r in regions:
            rows.append({
                "keyword": keyword,
                "region": r.get("geoName"),
                "geo_code": r.get("geoCode"),
                "interest": r.get(keyword),
            })

    path = OUT / "google_trends_regional.csv"
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["keyword", "region", "geo_code", "interest"])
            writer.writeheader()
            writer.writerows(rows)
    print(f"[Trends regional] {len(rows)} rows -> {path}")


def main():
    export_play_store_reviews()
    export_trends_interest()
    export_trends_regional()
    print(f"\nAll CSVs written to {OUT}")


if __name__ == "__main__":
    main()
