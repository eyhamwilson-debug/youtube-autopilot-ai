
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

REPORTS = Path("reports")
HISTORY_FILE = REPORTS / "history.json"
TRENDS_FILE = REPORTS / "trends.json"
OUTPUT_FILE = REPORTS / "trend_growth.json"

MAX_SNAPSHOTS = 30
HISTORY_DAYS = 60


def load_json(path, default):
    if not path.exists():
        return default

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        print(f"Warning: Could not read {path}. Starting fresh.")
        return default


def save_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def main():
    REPORTS.mkdir(exist_ok=True)

    trends = load_json(TRENDS_FILE, {})
    videos = trends.get("videos", [])

    if not videos:
        raise ValueError("No videos found in reports/trends.json")

    history = load_json(HISTORY_FILE, {"videos": {}})
    history.setdefault("videos", {})

    now = datetime.now(timezone.utc)
    now_text = now.isoformat()

    results = []

    for video in videos:
        video_id = video.get("video_id")

        if not video_id:
            continue

        views = int(video.get("views", 0) or 0)

        snapshots = history["videos"].setdefault(
            video_id, []
        )

        previous = snapshots[-1] if snapshots else None

        snapshot = {
            "captured_at": now_text,
            "views": views
        }

        snapshots.append(snapshot)
        snapshots[:] = snapshots[-MAX_SNAPSHOTS:]

        result = {
            "video_id": video_id,
            "title": video.get("title", ""),
            "channel": video.get("channel", ""),
            "url": video.get("url", ""),
            "current_views": views,
            "previous_views": None,
            "views_gained": None,
            "elapsed_hours": None,
            "views_per_hour": None,
            "growth_percent": None,
            "snapshots_count": len(snapshots),
            "status": "new"
        }

        if previous:
            previous_views = int(previous.get("views", 0))
            previous_time = datetime.fromisoformat(
                previous["captured_at"]
            )

            if previous_time.tzinfo is None:
                previous_time = previous_time.replace(
                    tzinfo=timezone.utc
                )

            elapsed_hours = (
                now - previous_time
            ).total_seconds() / 3600

            gained = views - previous_views

            result.update({
                "previous_views": previous_views,
                "views_gained": gained,
                "elapsed_hours": round(elapsed_hours, 2),
                "status": "tracked"
            })

            if elapsed_hours > 0:
                result["views_per_hour"] = round(
                    gained / elapsed_hours, 2
                )

            if previous_views > 0:
                result["growth_percent"] = round(
                    (gained / previous_views) * 100, 2
                )

        results.append(result)

    # حذف السجلات القديمة التي لم تعد تظهر
    cutoff = now - timedelta(days=HISTORY_DAYS)

    for video_id in list(history["videos"]):
        snapshots = history["videos"][video_id]

        if not snapshots:
            del history["videos"][video_id]
            continue

        last_seen = datetime.fromisoformat(
            snapshots[-1]["captured_at"]
        )

        if last_seen.tzinfo is None:
            last_seen = last_seen.replace(
                tzinfo=timezone.utc
            )

        if last_seen < cutoff:
            del history["videos"][video_id]

    tracked = [
        item for item in results
        if item["views_per_hour"] is not None
    ]

    tracked.sort(
        key=lambda item: item["views_per_hour"],
        reverse=True
    )

    report = {
        "generated_at": now_text,
        "videos_analyzed": len(results),
        "videos_with_growth_data": len(tracked),
        "note": (
            "النمو محسوب من الفرق بين لقطتي مشاهدات. "
            "الفيديو الجديد يحتاج فحصاً آخر لحساب النمو."
        ),
        "top_growing_videos": tracked,
        "all_videos": results
    }

    save_json(HISTORY_FILE, history)
    save_json(OUTPUT_FILE, report)

    print("\n===== YOUTUBE TREND TRACKER =====")
    print(f"Videos analyzed: {len(results)}")
    print(f"Videos tracked: {len(tracked)}")

    for rank, item in enumerate(tracked[:10], 1):
        print(
            f"\n{rank}. {item['title'][:80]}"
            f"\n   Gained: {item['views_gained']:,}"
            f"\n   Per hour: {item['views_per_hour']}"
            f"\n   Growth: {item['growth_percent']}%"
        )

    print("\nHistory saved:", HISTORY_FILE)
    print("Growth report saved:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
