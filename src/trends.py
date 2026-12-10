
import csv
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

import requests

API_URL = "https://www.googleapis.com/youtube/v3/videos"

REPORTS = Path("reports")
DATA = Path("data")
HISTORY_FILE = DATA / "view_history.json"

HISTORY_DAYS = 30


def load_history():
    if not HISTORY_FILE.exists():
        return {}

    try:
        return json.loads(
            HISTORY_FILE.read_text(encoding="utf-8")
        )
    except (json.JSONDecodeError, OSError):
        print("WARNING: Could not read view history. Starting new history.")
        return {}


def save_history(history):
    DATA.mkdir(exist_ok=True)

    HISTORY_FILE.write_text(
        json.dumps(history, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def update_history(rows, history, captured_at):
    cutoff = captured_at - timedelta(days=HISTORY_DAYS)
    cutoff_text = cutoff.isoformat()

    for row in rows:
        video_id = row["video_id"]
        views = row["views"]

        snapshots = history.get(video_id, [])

        # الاحتفاظ بالسجلات الحديثة فقط
        snapshots = [
            item for item in snapshots
            if item.get("captured_at", "") >= cutoff_text
        ]

        previous = snapshots[-1] if snapshots else None

        if previous:
            previous_views = int(previous.get("views", 0))
            previous_time = datetime.fromisoformat(
                previous["captured_at"]
            )

            elapsed_hours = (
                captured_at - previous_time
            ).total_seconds() / 3600

            views_gained = views - previous_views

            row["previous_views"] = previous_views
            row["views_gained"] = views_gained

            row["growth_percent"] = (
                round(
                    (views_gained / previous_views) * 100,
                    2
                )
                if previous_views > 0 else None
            )

            row["observed_hours"] = round(
                elapsed_hours, 2
            )

            row["views_per_hour_observed"] = (
                round(views_gained / elapsed_hours, 2)
                if elapsed_hours > 0 else None
            )

        else:
            row["previous_views"] = None
            row["views_gained"] = None
            row["growth_percent"] = None
            row["observed_hours"] = None
            row["views_per_hour_observed"] = None

        # إضافة قراءة المشاهدات الحالية
        snapshots.append({
            "captured_at": captured_at.isoformat(),
            "views": views
        })

        history[video_id] = snapshots

    save_history(history)


def main():
    api_key = os.environ.get("YOUTUBE_API_KEY")

    if not api_key:
        print(
            "ERROR: YOUTUBE_API_KEY is missing. "
            "Add it as a GitHub Actions secret."
        )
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

    response = requests.get(
        API_URL,
        params=params,
        timeout=30
    )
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
            "url": (
                "https://www.youtube.com/watch?v="
                f"{item.get('id', '')}"
            ),
        })

    rows.sort(
        key=lambda x: x["views"],
        reverse=True
    )

    captured_at = datetime.now(timezone.utc)

    history = load_history()
    update_history(rows, history, captured_at)

    report = {
        "generated_at": captured_at.isoformat(),
        "region_code": region,
        "category_id": category,
        "result_count": len(rows),
        "history_days": HISTORY_DAYS,
        "videos": rows,
    }

    REPORTS.mkdir(exist_ok=True)

    (REPORTS / "trends.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    csv_fields = [
        "video_id",
        "title",
        "channel",
        "published_at",
        "views",
        "likes",
        "comments",
        "url",
        "previous_views",
        "views_gained",
        "growth_percent",
        "observed_hours",
        "views_per_hour_observed"
    ]

    with (REPORTS / "trends.csv").open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=csv_fields
        )
        writer.writeheader()
        writer.writerows(rows)

    print(
        f"Saved {len(rows)} trending videos "
        f"for region {region}."
    )

    print("\n===== VIEW GROWTH TRACKER =====")

    for row in rows[:10]:
        gained = row["views_gained"]

        if gained is None:
            growth_text = "Waiting for next snapshot"
        else:
            growth_text = (
                f"+{gained:,} views | "
                f"{row['views_per_hour_observed']} views/hour"
            )

        print(
            f"{row['views']:>12,} views | "
            f"{growth_text} | "
            f"{row['title'][:75]}"
        )

    print(f"\nHistory saved: {HISTORY_FILE}")


if __name__ == "__main__":
    main()
