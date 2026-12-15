
import csv
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

REPORTS = Path("reports")
MIN_OBSERVED_HOURS = 1.0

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
    "forza", "need for speed",
    "gameplay", "gaming", "oynadim", "oynadım",
    "oyun", "oyunu", "oynuyorum", "oyuncu",
    "survival game", "simulator game"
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
    "live performance", "album", "single"
]

FILM_KEYWORDS = [
    "official trailer", "trailer", "teaser",
    "movie", "film", "series", "episode",
    "marvel", "avengers", "godzilla",
    "netflix", "hbo max", "disney"
]

RISK_KEYWORDS = [
    "full movie", "full episode",
    "official audio", "music video",
    "official soundtrack", "lyrics"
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
    title = str(title or "").lower()

    for keyword in keywords:
        pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"
        if re.search(pattern, title):
            return True

    return False


def classify(title):
    # Gaming has priority so game-related trailers or updates are not
    # incorrectly classified as film/TV content.
    if contains_keyword(title, GAME_KEYWORDS):
        return "gaming"

    if contains_keyword(title, MUSIC_KEYWORDS):
        return "music"

    if contains_keyword(title, FILM_KEYWORDS):
        return "film_tv"

    if contains_keyword(title, CHESS_KEYWORDS):
        return "chess"

    if contains_keyword(title, SPORTS_KEYWORDS):
        return "sports"

    return "general"


def number(value):
    try:
        if value is None or value == "":
            return 0
        return max(0, int(float(value)))
    except (ValueError, TypeError, OverflowError):
        return 0


def decimal(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else 0.0
    except (ValueError, TypeError, OverflowError):
        return 0.0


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


def calculate_age(published):
    try:
        date = datetime.fromisoformat(
            str(published).replace("Z", "+00:00")
        )

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        age = (
            datetime.now(timezone.utc) - date
        ).total_seconds() / 3600

        return max(age, 0.1)

    except (ValueError, TypeError):
        return 168.0


def analyze_video(video):
    views = number(video.get("views"))
    likes = number(video.get("likes"))
    comments = number(video.get("comments"))

    engagement = (likes + comments) / max(views, 1)

    age_hours = calculate_age(
        video.get("published_at", "")
    )

    lifetime_velocity = views / max(age_hours, 1)

    observed_hours = decimal(video.get("observed_hours"))
    views_gained = decimal(video.get("views_gained"))

    reliable = (
        observed_hours >= MIN_OBSERVED_HOURS
        and views_gained >= 0
    )

    observed_velocity = (
        views_gained / observed_hours
        if reliable else 0
    )

    velocity = (
        observed_velocity if reliable
        else lifetime_velocity
    )

    title = video.get("title", "")

    category = (
        "gaming"
        if str(video.get("category_id", "")) == "20"
        else classify(title)
    )

    return {
        "category": category,
        "views": views,
        "likes": likes,
        "comments": comments,
        "engagement": engagement,
        "age_hours": round(age_hours, 2),
        "lifetime_velocity": lifetime_velocity,
        "observed_hours": round(observed_hours, 3),
        "views_gained": views_gained,
        "observed_velocity": observed_velocity,
        "velocity": velocity,
        "observation_reliable": reliable,
        "velocity_source": (
            "observed" if reliable else "lifetime_estimate"
        ),
        "copyright_risk": contains_keyword(
            title, RISK_KEYWORDS
        )
    }


def normalize(values):
    if not values:
        return []

    values = [max(0, decimal(v)) for v in values]

    low = min(values)
    high = max(values)

    if high == low:
        return [0.5] * len(values)

    return [
        (value - low) / (high - low)
        for value in values
    ]


def freshness_score(age_hours):
    return max(0, 1 - age_hours / 168)


def main():
    videos = load_videos()

    if not videos:
        raise ValueError("لا توجد فيديوهات للتحليل.")

    analyzed = []

    for video in videos:
        metrics = analyze_video(video)
        if metrics["category"] == "gaming":
            analyzed.append({
                "video": video,
                "metrics": metrics
            })

    if not analyzed:
        raise ValueError(
            "لم يتم العثور على فيديوهات Gaming ضمن نتائج البحث. "
            "لن أختار أفلاماً أو محتوى عاماً بديلاً. "
            "يجب تحسين مصدر الترندات في src/trends.py ليجلب فيديوهات ألعاب."
        )

    views_scores = normalize([
        math.log10(item["metrics"]["views"] + 1)
        for item in analyzed
    ])

    velocity_scores = normalize([
        math.log10(item["metrics"]["velocity"] + 1)
        for item in analyzed
    ])

    engagement_scores = normalize([
        min(item["metrics"]["engagement"], 0.20)
        for item in analyzed
    ])

    growth_scores = normalize([
        math.log10(item["metrics"]["views_gained"] + 1)
        if item["metrics"]["observation_reliable"]
        else 0
        for item in analyzed
    ])

    for i, item in enumerate(analyzed):
        metrics = item["metrics"]

        reliable = metrics["observation_reliable"]

        # الأوزان تتغير حسب موثوقية الرصد.
        weights = {
            "views": 25,
            "velocity": 25 if reliable else 8,
            "engagement": 20,
            "freshness": 15,
            "growth": 15 if reliable else 0
        }

        components = {
            "views": views_scores[i],
            "velocity": velocity_scores[i],
            "engagement": engagement_scores[i],
            "freshness": freshness_score(metrics["age_hours"]),
            "growth": growth_scores[i]
        }

        total_weight = sum(weights.values())

        score = sum(
            components[key] * weights[key]
            for key in weights
        ) / total_weight * 100

        if metrics["copyright_risk"]:
            score -= 15

        item["score"] = round(
            max(0, min(score, 100)), 2
        )

    groups = {}

    for item in analyzed:
        # Safety filter: this file is now a Gaming-only selector.
        if item["metrics"]["category"] == "gaming":
            groups.setdefault("gaming", []).append(item)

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

        sample_count = len(items)

        # تخفيف أثر العينات الصغيرة دون اعتبارها فاشلة.
        prior_score = 40
        prior_strength = 3

        adjusted_score = (
            average_score * sample_count
            + prior_score * prior_strength
        ) / (sample_count + prior_strength)

        reliable_count = sum(
            item["metrics"]["observation_reliable"]
            for item in items
        )

        category_results.append({
            "category": category,
            "score": round(adjusted_score, 2),
            "raw_score": round(average_score, 2),
            "video_count": sample_count,
            "reliable_observations": reliable_count,
            "ideas": IDEAS.get(category, IDEAS["general"]),
            "evidence": [
                {
                    "title": item["video"].get("title", ""),
                    "channel": item["video"].get("channel", ""),
                    "views": item["metrics"]["views"],
                    "likes": item["metrics"]["likes"],
                    "comments": item["metrics"]["comments"],
                    "engagement_percent": round(
                        item["metrics"]["engagement"] * 100, 3
                    ),
                    "age_hours": item["metrics"]["age_hours"],
                    "views_gained": item["metrics"]["views_gained"],
                    "observed_hours": item["metrics"]["observed_hours"],
                    "views_per_hour": round(
                        item["metrics"]["velocity"], 2
                    ),
                    "velocity_source": item["metrics"]["velocity_source"],
                    "score": item["score"],
                    "copyright_risk": item["metrics"]["copyright_risk"],
                    "url": item["video"].get("url", "")
                }
                for item in top_items
            ]
        })

    category_results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    reliable_total = sum(
        item["metrics"]["observation_reliable"]
        for item in analyzed
    )

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "videos_analyzed": len(videos),
        "reliable_observations": reliable_total,
        "warning": (
            "التقييم تقديري. سرعة المشاهدات المرصودة لا تستخدم "
            "إلا بعد ساعة رصد على الأقل. سرعة الفيديو منذ نشره "
            "تقدير مساعد وليست قياساً مباشراً للنمو. "
            "مؤشرات حقوق النشر أولية ولا تثبت وجود مخالفة."
        ),
        "ranked_categories": category_results,
        "recommended_category": "gaming"
    }

    REPORTS.mkdir(parents=True, exist_ok=True)

    output = REPORTS / "selected_ideas.json"

    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\n===== GAMING-ONLY YOUTUBE ANALYSIS =====")
    print(f"Videos analyzed: {len(videos)}")
    print(f"Reliable observations: {reliable_total}")

    for rank, category in enumerate(category_results, 1):
        print(
            f"\n{rank}. {category['category']} "
            f"| Score: {category['score']}"
        )
        print(f"Videos: {category['video_count']}")
        print(
            f"Reliable observations: "
            f"{category['reliable_observations']}"
        )

        for idea in category["ideas"]:
            print(f" - {idea}")

    print("\nRecommended:", result["recommended_category"])
    print("Saved:", output)


if __name__ == "__main__":
    main()
