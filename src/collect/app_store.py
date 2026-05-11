"""
Collect App Store (iOS) and Google Play Store reviews for competitor apps.
No API key required — uses app-store-scraper and google-play-scraper.
"""

import json
import time
from pathlib import Path

import yaml
from tqdm import tqdm

RAW_DIR = Path(__file__).parents[2] / "data" / "raw"
CONFIG_PATH = Path(__file__).parents[2] / "config" / "config.yaml"

# Country codes to pull App Store reviews from
IOS_COUNTRIES = ["eg", "sa", "ae", "kw", "qa"]
PLAY_COUNTRIES = ["eg", "sa", "ae", "kw", "qa"]


def load_config() -> dict:
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)


def scrape_ios(app_name: str, ios_id: str, countries: list, review_count: int = 200) -> dict:
    from app_store_scraper import AppStore

    all_reviews = []
    for country in countries:
        try:
            app = AppStore(country=country, app_name=app_name.lower().replace(" ", "-"), app_id=ios_id)
            app.review(how_many=review_count)
            for r in (app.reviews or []):
                r["_country"] = country
                r["_app"] = app_name
                r["_store"] = "ios"
            all_reviews.extend(app.reviews or [])
            time.sleep(1.5)
        except Exception as e:
            print(f"  iOS [{country}] {app_name}: {e}")

    return {"app": app_name, "ios_id": ios_id, "reviews": all_reviews, "count": len(all_reviews)}


def scrape_android(app_name: str, android_id: str, countries: list, review_count: int = 200) -> dict:
    from google_play_scraper import reviews, Sort

    all_reviews = []
    for country in countries:
        try:
            result, _ = reviews(
                android_id,
                lang="en",
                country=country,
                sort=Sort.NEWEST,
                count=review_count,
            )
            for r in result:
                r["_country"] = country
                r["_app"] = app_name
                r["_store"] = "android"
            all_reviews.extend(result)
            time.sleep(1.5)
        except Exception as e:
            print(f"  Android [{country}] {app_name}: {e}")

    return {"app": app_name, "android_id": android_id, "reviews": all_reviews, "count": len(all_reviews)}


def scrape_app_details(android_id: str) -> dict:
    """Pull overall rating, installs, category for a Play Store app."""
    from google_play_scraper import app as app_detail

    try:
        return app_detail(android_id, lang="en", country="us")
    except Exception as e:
        print(f"  App details failed for {android_id}: {e}")
        return {}


def run(save: bool = True) -> dict:
    cfg = load_config()
    apps = cfg["competitor_apps"]
    results = {"ios": [], "android": [], "app_details": []}

    print("\n[App Store] Fetching iOS reviews...")
    for app in tqdm(apps):
        data = scrape_ios(app["name"], app["ios_id"], IOS_COUNTRIES)
        results["ios"].append(data)

    print("\n[Play Store] Fetching Android reviews...")
    for app in tqdm(apps):
        data = scrape_android(app["name"], app["android_id"], PLAY_COUNTRIES)
        results["android"].append(data)

    print("\n[Play Store] Fetching app metadata...")
    for app in tqdm(apps):
        detail = scrape_app_details(app["android_id"])
        if detail:
            results["app_details"].append({
                "name": app["name"],
                "title": detail.get("title"),
                "score": detail.get("score"),
                "ratings": detail.get("ratings"),
                "installs": detail.get("installs"),
                "realInstalls": detail.get("realInstalls"),
                "category": detail.get("genre"),
                "description": detail.get("description", "")[:500],
                "developer": detail.get("developer"),
                "released": detail.get("released"),
                "updated": detail.get("updated"),
            })
        time.sleep(1)

    if save:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        out = RAW_DIR / "app_store_raw.json"
        with open(out, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, default=str, indent=2)
        print(f"\n[App Store] Saved -> {out}")

    return results


if __name__ == "__main__":
    run()
