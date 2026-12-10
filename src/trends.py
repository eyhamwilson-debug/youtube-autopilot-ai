import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

API_URL = "https://www.googleapis.com/youtube/v3/videos"


def main():
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        print("ERROR: YOUTUBE_API_KEY is missing. Add it as a GitHub Actions secret.")
        sys.exit(1)

    region = os.environ.get("REGION_CODE", "TR").upper()
    category = os.environ.get("VIDEO_CATEGORY_ID", "0")
    max_results = int(os.environ.get("MAX_RESULTS", "50"))

    params = {
        "part": "snippet,statistics,contentDetails",
        "chart": "mostPopular",
        "regionCode": region,
        "videoCategoryId": category,
        "maxResults": max_results,
        "key": api_key,
    }

    response = requests.get(API_URL, params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()

    rows = []
    for item in payload.get("items", []):
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        rows.append({
            "video_id": item.get("id", ""),
            "title": snippet.get("title", ""),
            "channel": snippet.get("channelTitle", ""),
            "published_at": snippet.get("publishedAt", ""),
            "views": int(stats.get("viewCount", 0)),
            "likes": int(stats.get("likeCount", 0)),
            "comments": int(stats.get("commentCount", 0)),
            "url": f"https://www.youtube.com/watch?v={item.get('id', '')}",
        })

    rows.sort(key=lambda x: x["views"], reverse=True)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "region_code": region,
        "category_id": category,
        "result_count": len(rows),
        "videos": rows,
    }

    out = Path("reports")
    out.mkdir(exist_ok=True)
    (out / "trends.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    with (out / "trends.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else [
            "video_id", "title", "channel", "published_at", "views",
            "likes", "comments", "url"
        ])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} trending videos for region {region}.")
    for row in rows[:10]:
        print(f"{row['views']:>10,} views | {row['title'][:100]} | {row['url']}")


if __name__ == "__main__":
    main()
