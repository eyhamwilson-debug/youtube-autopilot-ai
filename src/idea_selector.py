
import csv
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

REPORTS = Path("reports")

GAME_KEYWORDS = [
    "gta", "grand theft auto", "minecraft", "roblox",
    "pubg", "fortnite", "valorant", "counter strike",
    "counter-strike", "cs2", "call of duty", "warzone",
    "free fire", "efootball", "fifa", "pes",
    "euro truck simulator", "ets2", "farming simulator",
    "ready or not", "bodycam", "among us",
    "red dead redemption", "rdr2", "cyberpunk",
    "assassin's creed", "hitman", "the sims",
    "resident evil", "subnautica", "elden ring",
    "forza", "need for speed"
]

CHESS_KEYWORDS = [
    "chess", "satranç", "gukesh",
    "fide", "checkmate", "şah mat"
]

SPORTS_KEYWORDS = [
    "football", "soccer", "basketball", "tennis",
    "volleyball", "boxing", "ufc", "formula 1",
    "f1 race", "maç özeti", "gol", "transfer"
]

MUSIC_KEYWORDS = [
    "official audio", "music video", "lyrics",
    "remix", "song", "şarkı", "sarki",
    "official video", "live performance",
    "album", "single"
]

FILM_KEYWORDS = [
    "trailer", "teaser", "official trailer",
    "movie", "film", "series", "episode",
    "marvel", "avengers", "godzilla",
    "netflix", "hbo max", "disney"
]

RISK_KEYWORDS = [
    "official trailer", "teaser", "full movie",
    "full episode", "official audio",
    "music video", "official soundtrack",
    "lyrics"
]

IDEAS = {
    "gaming": [
        "تحدي أصلي داخل لعبة رائجة بقواعد غير معتادة",
        "تجربة هدف صعب داخل لعبة معروفة",
        "مقارنة استراتيجيات وطرق لعب مختلفة",
        "قصة لعب أصلية بتعليق صوتي ومونتاج خاص",
        "اختبار أسرار وميزات داخل لعبة مشهورة"
    ],
    "chess": [
        "شرح مباراة شطرنج مثيرة بأسلوب مبسط",
        "تحليل أخطاء واستراتيجيات اللاعبين",
        "تحديات شطرنج للمبتدئين",
        "شرح حركة أو خدعة شطرنج غير متوقعة"
    ],
    "sports": [
        "تحليل مباراة أو حدث رياضي",
        "شرح قصة لاعب أو فريق",
        "مقارنة أداء اللاعبين والإحصائيات",
        "شرح لحظات رياضية مثيرة"
    ],
    "film_tv": [
        "تحليل قصة أو شخصية بأسلوب أصلي",
        "شرح نظريات وتوقعات حول الأعمال الترفيهية",
        "مقارنة شخصيات وأحداث مع تحليل خاص"
    ],
    "music": [
        "تحليل اتجاه موسيقي بأسلوب أصلي",
        "شرح تطور نوع موسيقي أو ظاهرة موسيقية"
    ],
    "general": [
        "قصة معلوماتية مشوقة ببحث وتعليق أصلي",
        "تجربة أو تحدٍ بفكرة مبتكرة",
        "شرح موضوع رائج بأسلوب مبسط"
    ]
}


def contains_keyword(title, keywords):
    title = title.lower()

    for keyword in keywords:
        pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"
        if re.search(pattern, title):
            return True

    return False


def classify(title):
    if contains_keyword(title, MUSIC_KEYWORDS):
        return "music"

    if contains_keyword(title, FILM_KEYWORDS):
        return "film_tv"

    if contains_keyword(title, CHESS_KEYWORDS):
        return "chess"

    if contains_keyword(title, SPORTS_KEYWORDS):
        return "sports"

    if contains_keyword(title, GAME_KEYWORDS):
        return "gaming"

    return "general"


def number(value):
    try:
        return int(value or 0)
    except (ValueError, TypeError):
        return 0


def load_videos():
    json_file = REPORTS / "trends.json"
    csv_file = REPORTS / "trends.csv"

    if json_file.exists():
        data = json.loads(
            json_file.read_text(encoding="utf-8")
        )
        return data.get("videos", [])

    if csv_file.exists():
        with csv_file.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:
            return list(csv.DictReader(file))

    raise FileNotFoundError(
        "لم أجد reports/trends.json أو reports/trends.csv"
    )


def analyze_video(video):
    title = video.get("title", "")
    views = number(video.get("views"))
    likes = number(video.get("likes"))
    comments = number(video.get("comments"))

    engagement = (likes + comments) / max(views, 1)

    published = video.get("published_at", "")

    try:
        date = datetime.fromisoformat(
            published.replace("Z", "+00:00")
        )

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        age_hours = max(
            (datetime.now(timezone.utc) - date).total_seconds()
            / 3600,
            1
        )
    except (ValueError, TypeError):
        age_hours = 168

    category = classify(title)

    copyright_risk = contains_keyword(
        title, RISK_KEYWORDS
    )

    return {
        "category": category,
        "views": views,
        "likes": likes,
        "comments": comments,
        "engagement": engagement,
        "age_hours": age_hours,
        "views_per_hour_estimate": views / age_hours,
        "copyright_risk": copyright_risk
    }


def normalize(values):
    if not values:
        return []

    low = min(values)
    high = max(values)

    if high == low:
        return [0.5] * len(values)

    return [
        (value - low) / (high - low)
        for value in values
    ]


def main():
    videos = load_videos()

    if not videos:
        raise ValueError("لا توجد فيديوهات للتحليل.")

    analyzed = []

    for video in videos:
        analyzed.append({
            "video": video,
            "metrics": analyze_video(video)
        })

    views_scores = normalize([
        math.log10(item["metrics"]["views"] + 1)
        for item in analyzed
    ])

    speed_scores = normalize([
        math.log10(
            item["metrics"]["views_per_hour_estimate"] + 1
        )
        for item in analyzed
    ])

    engagement_scores = normalize([
        min(item["metrics"]["engagement"], 0.20)
        for item in analyzed
    ])

    for i, item in enumerate(analyzed):
        metrics = item["metrics"]

        score = (
            views_scores[i] * 35
            + speed_scores[i] * 30
            + engagement_scores[i] * 20
            + (15 if metrics["age_hours"] <= 72 else 5)
        )

        if metrics["copyright_risk"]:
            score -= 30

        if metrics["category"] == "music":
            score -= 15

        if metrics["category"] == "film_tv":
            score -= 15

        item["score"] = round(max(score, 0), 2)

    groups = {}

    for item in analyzed:
        category = item["metrics"]["category"]
        groups.setdefault(category, []).append(item)

    category_results = []

    for category, items in groups.items():
        items.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        top_items = items[:5]

        average_score = sum(
            item["score"] for item in top_items
        ) / len(top_items)

        # موازنة التقييم حسب حجم العينة
        sample_count = len(items)
        prior_score = 40
        prior_strength = 5

        adjusted_score = (
            average_score * sample_count
            + prior_score * prior_strength
        ) / (sample_count + prior_strength)

        category_results.append({
            "category": category,
            "score": round(adjusted_score, 2),
            "raw_score": round(average_score, 2),
            "video_count": len(items),
            "ideas": IDEAS[category],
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
        key=lambda item: item["score"],
        reverse=True
    )

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "videos_analyzed": len(videos),
        "warning": (
            "التصنيف يعتمد على كلمات مفتاحية، "
            "والتقييم أولي ولا يضمن نجاح المحتوى."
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

    print("\n===== YOUTUBE CONTENT ANALYSIS =====")
    print(f"Videos analyzed: {len(videos)}")

    for rank, category in enumerate(category_results, 1):
        print(
            f"\n{rank}. {category['category']} "
            f"| Score: {category['score']}"
        )

        print(f"Videos: {category['video_count']}")

        for idea in category["ideas"]:
            print(f" - {idea}")

    print("\nRecommended:", result["recommended_category"])
    print("Saved:", output)


if __name__ == "__main__":
    main()
