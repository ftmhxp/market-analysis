"""
Master data collection runner.
Usage:
    python run_collection.py              # run all available collectors
    python run_collection.py --trends     # Google Trends only (no key needed)
    python run_collection.py --apps       # App Store only (no key needed)
    python run_collection.py --reddit     # Reddit (needs secrets.yaml)
    python run_collection.py --youtube    # YouTube (needs secrets.yaml)
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def run_trends():
    print("=" * 60)
    print("GOOGLE TRENDS COLLECTION")
    print("=" * 60)
    from src.collect.google_trends import run
    run()


def run_apps():
    print("=" * 60)
    print("APP STORE / PLAY STORE COLLECTION")
    print("=" * 60)
    from src.collect.app_store import run
    run()


def run_reddit():
    print("=" * 60)
    print("REDDIT COLLECTION")
    print("=" * 60)
    from src.collect.reddit_collector import run
    run()


def run_youtube():
    print("=" * 60)
    print("YOUTUBE COLLECTION")
    print("=" * 60)
    from src.collect.youtube_collector import run
    run()


def main():
    parser = argparse.ArgumentParser(description="Market analysis data collector")
    parser.add_argument("--trends", action="store_true", help="Run Google Trends collector")
    parser.add_argument("--apps", action="store_true", help="Run App Store collector")
    parser.add_argument("--reddit", action="store_true", help="Run Reddit collector (needs API key)")
    parser.add_argument("--youtube", action="store_true", help="Run YouTube collector (needs API key)")
    args = parser.parse_args()

    run_all = not any([args.trends, args.apps, args.reddit, args.youtube])

    if args.trends or run_all:
        try:
            run_trends()
        except Exception as e:
            print(f"[Trends] FAILED: {e}")

    if args.apps or run_all:
        try:
            run_apps()
        except Exception as e:
            print(f"[Apps] FAILED: {e}")

    if args.reddit or run_all:
        try:
            run_reddit()
        except Exception as e:
            print(f"[Reddit] SKIPPED: {e}")

    if args.youtube or run_all:
        try:
            run_youtube()
        except Exception as e:
            print(f"[YouTube] SKIPPED: {e}")

    print("\nCollection complete. Raw files in data/raw/")


if __name__ == "__main__":
    main()
