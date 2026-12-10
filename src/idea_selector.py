
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path

REPORTS = Path("reports")

KEYWORDS = {
    "gaming": [
        "gta", "minecraft", "roblox", "game", "gaming",
        "oyun", "oynadım", "police", "simulator",
        "survival", "gameplay"
    ],
    "film_tv": [
        "trailer", "teaser", "official", "movie",
        "film", "series", "episode", "marvel",
        "godzilla", "avengers"
    ],
    "music": [
        "music", "song", "official audio", "lyrics",
        "remix", "audio", "topic", "şarkı"
    ],
}

RISK_WORDS = [
    "trailer", "teaser", "official soundtrack",
    "official audio", "lyrics", "full movie",
    "full episode", "music video"
]

IDEA_TEMPLATES = {
    "gaming": [
        "تحدي داخل لعبة مشهورة بقواعد غير معتادة",
        "تجربة لعبة ومحاولة تحقيق هدف صعب",
        "مقارنة طرق اللعب واكتشاف أفضل استراتيجية",
        "قصة لعب أصلية بتعليق صوتي ومونتاج خاص"
    ],
    "film_tv": [
        "تحليل نظريات وتوقعات حول الأعمال الترفيهية",
        "شرح قصة أو شخصية بأسلوب أصلي",
        "مقارنة أعمال وشخصيات مع تحليل خاص"
    ],
    "music": [
        "محتوى تحليلي عن اتجاهات الموسيقى",
        "شرح تطور نوع موسيقي أو ظاهرة موسيقية"
    ],
    "general": [
        "قصة معلوماتية مشوقة ببحث وتعليق أصلي",
        "تجربة أو تحدٍ بفكرة مبتكرة",
        "شرح موضوع رائج بأسلوب مبسط"
    ],
}


def load_videos():
    json_file = REPORTS / "trends.json"
    csv_file = REPORTS / "trends.csv"

    if json_file.exists():
        data = json.loads(json_file.read_text(encoding="utf-8"))
        return data.get("videos", [])

    if csv_file.exists():
        with csv_file.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:
            return list(csv.DictReader(file))

    raise FileNotFoundError(
        "لم أجد reports/trends.json أو reports/trends.csv"
    )


def classify(title):
    title_lower = title.lower()

    for category, words in KEYWORDS.items():
        if any(word in title_lower for word in words):
            return category

    return "general"


def number(value):
    try:
        return int(value or 0)
    except (ValueError, TypeError):
        return 0


def video_metrics(video):
    title = video.get("title", "")
    views = number(video.get("views"))
    likes = number(video.get("likes"))
    comments = number(video.get("comments"))

    engagement = (likes + comments) / max(views, 1)

    published = video.get("published_at", "")
    try:
        published_date = datetime.fromisoformat(
            published.replace("Z", "+00:00")
        )
        age_hours = max(
            (datetime.now(timezone.utc) - published_date).total_seconds()
            / 3600,
            1
        )
    except (ValueError, TypeError):
        age_hours = 168

    views_per_hour = views / age_hours

    risk = any(
        word in title.lower() for word in RISK_WORDS
    )

    return {
        "category": classify(title),
        "views": views,
        "likes": likes,
        "comments": comments,
        "engagement": engagement,
        "age_hours": age_hours,
        "views_per_hour": views_per_hour,
        "copyright_risk": risk,
    }


def normalize(values):
    if not values:
        return []

    low = min(values)
    high = max(values)

    if high == low:
        return [0.5] * len(values)

    return [(value - low) / (high - low) for value in values]


def main():
    videos = load_videos()

    if not videos:
        raise ValueError("ملف الترندات لا يحتوي على فيديوهات.")

    analyzed = []

    for video in videos:
        metrics = video_metrics(video)
        analyzed.append({
            "video": video,
            "metrics": metrics
        })

    views_scores = normalize([
        math.log10(item["metrics"]["views"] + 1)
        for item in analyzed
    ])

    speed_scores = normalize([
        math.log10(item["metrics"]["views_per_hour"] + 1)
        for item in analyzed
    ])

    engagement_scores = normalize([
        min(item["metrics"]["engagement"], 0.20)
        for item in analyzed
    ])

    for index, item in enumerate(analyzed):
        metrics = item["metrics"]

        score = (
            views_scores[index] * 35
            + speed_scores[index] * 30
            + engagement_scores[index] * 20
            + (15 if metrics["age_hours"] <= 72 else 5)
        )

        if metrics["copyright_risk"]:
            score -= 30

        if metrics["category"] == "music":
            score -= 15

        if metrics["category"] == "film_tv":
            score -= 15

        item["score"] = round(max(score, 0), 2)

    # تجميع النتائج حسب نوع المحتوى
    groups = {}

    for item in analyzed:
        category = item["metrics"]["category"]
        groups.setdefault(category, []).append(item)

    category_results = []

    for category, items in groups.items():
        items.sort(key=lambda x: x["score"], reverse=True)
        top_items = items[:5]

        average_score = sum(
            item["score"] for item in top_items
        ) / len(top_items)

        category_results.append({
            "category": category,
            "score": round(average_score, 2),
            "video_count": len(items),
            "ideas": IDEA_TEMPLATES[category],
            "evidence": [
                {
                    "title": item["video"].get("title", ""),
                    "channel": item["video"].get("channel", ""),
                    "views": item["metrics"]["views"],
                    "score": item["score"],
                    "url": item["video"].get("url", "")
                }
                for item in top_items
            ]
        })

    category_results.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "videos_analyzed": len(videos),
        "warning": (
            "هذا تقييم أولي مبني على عينة الترندات، "
            "وليس ضماناً لنجاح القناة أو تحقيق الربح."
        ),
        "ranked_categories": category_results,
        "recommended_category": (
            category_results[0]["category"]
            if category_results else None
        )
    }

    REPORTS.mkdir(exist_ok=True)

    output = REPORTS / "selected_ideas.json"
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\n===== AI CONTENT IDEA SELECTOR =====")
    print(f"Videos analyzed: {len(videos)}")

    for rank, category in enumerate(category_results, 1):
        print(
            f"\n{rank}. {category['category']} "
            f"| Score: {category['score']}"
        )

        for idea in category["ideas"]:
            print(f"   - {idea}")

    print(f"\nSaved report: {output}")


if __name__ == "__main__":
    main()
