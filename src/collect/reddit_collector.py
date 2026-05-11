"""
Collect Reddit posts & comments about fitness apps and trainers.
Requires a free Reddit API app — see README for setup instructions.
Set credentials in config/secrets.yaml.
"""

import json
from pathlib import Path

import yaml
from tqdm import tqdm

RAW_DIR = Path(__file__).parents[2] / "data" / "raw"
CONFIG_PATH = Path(__file__).parents[2] / "config" / "config.yaml"
SECRETS_PATH = Path(__file__).parents[2] / "config" / "secrets.yaml"


def load_config() -> dict:
    with open(CONFIG_PATH) as f:
        base = yaml.safe_load(f)
    if SECRETS_PATH.exists():
        with open(SECRETS_PATH) as f:
            secrets = yaml.safe_load(f) or {}
        base["api_keys"].update(secrets.get("api_keys", {}))
    return base


def build_reddit(cfg: dict):
    import praw

    keys = cfg["api_keys"]
    client_id = keys.get("reddit_client_id", "")
    client_secret = keys.get("reddit_client_secret", "")
    user_agent = keys.get("reddit_user_agent", "market-analysis-bot/1.0")

    if not client_id or not client_secret:
        raise EnvironmentError(
            "Reddit API credentials missing.\n"
            "  1. Go to https://www.reddit.com/prefs/apps\n"
            "  2. Create a 'script' app\n"
            "  3. Add client_id and client_secret to config/secrets.yaml"
        )

    return praw.Reddit(client_id=client_id, client_secret=client_secret, user_agent=user_agent)


def serialize_post(post) -> dict:
    return {
        "id": post.id,
        "title": post.title,
        "selftext": post.selftext[:2000],
        "score": post.score,
        "num_comments": post.num_comments,
        "upvote_ratio": post.upvote_ratio,
        "url": post.url,
        "subreddit": str(post.subreddit),
        "created_utc": post.created_utc,
        "author": str(post.author),
        "link_flair_text": post.link_flair_text,
    }


def collect_subreddit_search(reddit, subreddit_name: str, query: str, limit: int) -> list:
    sub = reddit.subreddit(subreddit_name)
    posts = []
    try:
        for post in sub.search(query, sort="relevance", time_filter="year", limit=limit):
            posts.append(serialize_post(post))
    except Exception as e:
        print(f"  Warning: r/{subreddit_name} search '{query}' failed — {e}")
    return posts


def collect_hot_posts(reddit, subreddit_name: str, limit: int = 100) -> list:
    sub = reddit.subreddit(subreddit_name)
    posts = []
    try:
        for post in sub.hot(limit=limit):
            posts.append(serialize_post(post))
    except Exception as e:
        print(f"  Warning: r/{subreddit_name} hot failed — {e}")
    return posts


def run(save: bool = True) -> dict:
    cfg = load_config()
    reddit = build_reddit(cfg)

    subreddits = cfg["reddit"]["subreddits"]
    search_terms = cfg["reddit"]["search_terms"]
    limit = cfg["reddit"]["limit"]

    results = {"searches": [], "hot_posts": []}

    print("\n[Reddit] Searching for fitness app discussions...")
    for subreddit in tqdm(subreddits, desc="Subreddits"):
        for term in search_terms:
            posts = collect_subreddit_search(reddit, subreddit, term, limit=min(limit, 100))
            if posts:
                results["searches"].append({
                    "subreddit": subreddit,
                    "query": term,
                    "posts": posts,
                    "count": len(posts),
                })

    print("\n[Reddit] Collecting hot posts from fitness subreddits...")
    for subreddit in tqdm(subreddits, desc="Hot posts"):
        posts = collect_hot_posts(reddit, subreddit, limit=200)
        results["hot_posts"].append({
            "subreddit": subreddit,
            "posts": posts,
            "count": len(posts),
        })

    total = sum(s["count"] for s in results["searches"]) + sum(h["count"] for h in results["hot_posts"])
    print(f"\n[Reddit] Collected {total} posts total.")

    if save:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        out = RAW_DIR / "reddit_raw.json"
        with open(out, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, default=str, indent=2)
        print(f"[Reddit] Saved -> {out}")

    return results


if __name__ == "__main__":
    run()
