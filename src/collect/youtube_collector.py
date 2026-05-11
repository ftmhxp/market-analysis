"""
Collect YouTube channel and video data for fitness trainers in target EMEA markets.
Requires a free YouTube Data API v3 key — see README for setup.
Set the key in config/secrets.yaml under api_keys.youtube.

Free quota: 10,000 units/day. Search costs 100 units each, so max ~100 searches/day.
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


def build_youtube(api_key: str):
    from googleapiclient.discovery import build

    if not api_key:
        raise EnvironmentError(
            "YouTube API key missing.\n"
            "  1. Go to https://console.cloud.google.com/\n"
            "  2. Enable 'YouTube Data API v3'\n"
            "  3. Create an API key\n"
            "  4. Add it to config/secrets.yaml under api_keys.youtube"
        )
    return build("youtube", "v3", developerKey=api_key)


def search_channels(youtube, query: str, max_results: int = 50) -> list:
    """Search for YouTube channels matching a query."""
    channels = []
    request = youtube.search().list(
        q=query,
        part="snippet",
        type="channel",
        maxResults=min(max_results, 50),
        relevanceLanguage="en",
    )
    response = request.execute()

    for item in response.get("items", []):
        snippet = item.get("snippet", {})
        channels.append({
            "channel_id": item["id"].get("channelId"),
            "title": snippet.get("title"),
            "description": snippet.get("description", "")[:300],
            "published_at": snippet.get("publishedAt"),
            "thumbnail": snippet.get("thumbnails", {}).get("default", {}).get("url"),
            "_query": query,
        })
    return channels


def get_channel_stats(youtube, channel_ids: list) -> list:
    """Fetch subscriber count, view count, video count for a batch of channel IDs."""
    if not channel_ids:
        return []
    request = youtube.channels().list(
        part="snippet,statistics,contentDetails",
        id=",".join(channel_ids[:50]),
    )
    response = request.execute()
    stats = []
    for item in response.get("items", []):
        s = item.get("statistics", {})
        sn = item.get("snippet", {})
        stats.append({
            "channel_id": item["id"],
            "title": sn.get("title"),
            "country": sn.get("country"),
            "subscriber_count": s.get("subscriberCount"),
            "view_count": s.get("viewCount"),
            "video_count": s.get("videoCount"),
            "published_at": sn.get("publishedAt"),
            "description": sn.get("description", "")[:300],
        })
    return stats


def search_videos(youtube, query: str, max_results: int = 50) -> list:
    """Search for videos and return view/like data."""
    videos = []
    request = youtube.search().list(
        q=query,
        part="snippet",
        type="video",
        maxResults=min(max_results, 50),
        order="relevance",
    )
    response = request.execute()
    video_ids = [item["id"].get("videoId") for item in response.get("items", []) if item["id"].get("videoId")]

    if video_ids:
        stats_req = youtube.videos().list(
            part="snippet,statistics",
            id=",".join(video_ids),
        )
        stats_resp = stats_req.execute()
        for item in stats_resp.get("items", []):
            sn = item.get("snippet", {})
            st = item.get("statistics", {})
            videos.append({
                "video_id": item["id"],
                "title": sn.get("title"),
                "channel_id": sn.get("channelId"),
                "channel_title": sn.get("channelTitle"),
                "published_at": sn.get("publishedAt"),
                "view_count": st.get("viewCount"),
                "like_count": st.get("likeCount"),
                "comment_count": st.get("commentCount"),
                "tags": sn.get("tags", [])[:10],
                "_query": query,
            })
    return videos


def run(save: bool = True) -> dict:
    cfg = load_config()
    api_key = cfg["api_keys"].get("youtube", "")
    youtube = build_youtube(api_key)

    queries = cfg["youtube"]["queries"]
    max_results = cfg["youtube"]["max_results"]
    results = {"channels": [], "channel_stats": [], "videos": []}

    print("\n[YouTube] Searching for fitness channels...")
    all_channel_ids = set()
    for query in tqdm(queries, desc="Channel searches"):
        channels = search_channels(youtube, query, max_results)
        results["channels"].extend(channels)
        for ch in channels:
            if ch["channel_id"]:
                all_channel_ids.add(ch["channel_id"])

    print(f"\n[YouTube] Fetching stats for {len(all_channel_ids)} unique channels...")
    channel_ids_list = list(all_channel_ids)
    for i in range(0, len(channel_ids_list), 50):
        batch = channel_ids_list[i : i + 50]
        stats = get_channel_stats(youtube, batch)
        results["channel_stats"].extend(stats)

    print("\n[YouTube] Searching for fitness videos...")
    for query in tqdm(queries, desc="Video searches"):
        videos = search_videos(youtube, query, max_results)
        results["videos"].extend(videos)

    print(
        f"\n[YouTube] Collected {len(results['channels'])} channels, "
        f"{len(results['channel_stats'])} channel stats, "
        f"{len(results['videos'])} videos."
    )

    if save:
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        out = RAW_DIR / "youtube_raw.json"
        with open(out, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, default=str, indent=2)
        print(f"[YouTube] Saved -> {out}")

    return results


if __name__ == "__main__":
    run()
