
import csv
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

REPORTS = Path("reports")

# لا نستخدم سرعة المشاهدات إلا إذا مرّت ساعة على الأقل بين الرصدين.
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
    title = str(title or "").lower()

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
        if value is None or value == "":
            return 0

        return max(0, int(float(value)))

    except (ValueError, TypeError, OverflowError):
        return 0


def decimal(value):
    try:
        result = float(value)

        if not math.isfinite(result):
            return 0.0

        return result

    except (ValueError, TypeError, OverflowError):
        return 0.0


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
    title = video.get("title", "")

    views = number(video.get("views"))
    likes = number(video.get("likes"))
    comments = number(video.get("comments"))

    engagement = (likes + comments) / max(views, 1)

    age_hours = calculate_age(
        video.get("published_at", "")
    )

    # سرعة المشاهدات منذ نشر الفيديو، وهي تقدير تقريبي فقط.
    lifetime_velocity = views / max(age_hours, 1)

    # بيانات المقارنة بين آخر عمليتي رصد.
    observed_hours = decimal(
        video.get("observed_hours")
    )

    views_gained = decimal(
        video.get("views_gained")
    )

    observed_velocity = 0.0
    observation_reliable = False

    if (
        observed_hours >= MIN_OBSERVED_HOURS
        and views_gained >= 0
    ):
        observed_velocity = (
            views_gained / observed_hours
        )

        observation_reliable = True

    # نعتمد على السرعة المرصودة عندما تكون فترة القياس كافية.
    # وإلا نستخدم سرعة عمر الفيديو بوزن أقل.
    if observation_reliable:
        velocity = observed_velocity
        velocity_source = "observed"
    else:
        velocity = lifetime_velocity
        velocity_source = "lifetime_estimate"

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
        "age_hours": round(age_hours, 2),
        "lifetime_velocity": round(lifetime_velocity, 2),
        "observed_hours": round(observed_hours, 3),
        "views_gained": round(views_gained, 2),
        "observed_velocity": round(observed_velocity, 2),
        "velocity": round(velocity, 2),
        "velocity_source": velocity_source,
        "observation_reliable": observation_reliable,
        "copyright_risk": copyright_risk
    }


def normalize(values):
    if not values:
        return []

    values = [
        max(0, decimal(value))
        for value in values
    ]

    low = min(values)
    high = max(values)

    if high == low:
        return [0.5] * len(values)

    return [
        (value - low) / (high - low)
        for value in values
    ]


def freshness_score(age_hours):
    """
    تقييم الحداثة:
    أعلى تقييم للفيديوهات الجديدة،
    وينخفض تدريجياً مع مرور الوقت.
    """
    return max(
        0,
        1 - (age_hours / 168)
    )


def main():
    videos = load_videos()

    if not videos:
        raise ValueError("لا توجد فيديوهات للتحليل.")

    analyzed = []

    for video in videos:
        metrics = analyze_video(video)

        analyzed.append({
            "video": video,
            "metrics": metrics
        })

    # تحويل الأرقام إلى نطاق قابل للمقارنة.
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
        math.log10(
            max(item["metrics"]["views_gained"], 0) + 1
        )
        if item["metrics"]["observation_reliable"]
        else 0
        for item in analyzed
    ])

    for i, item in enumerate(analyzed):
        metrics = item["metrics"]

        freshness = freshness_score(
            metrics["age_hours"]
        )

        # السرعة المرصودة تحصل على وزن أكبر من التقدير القديم.
        velocity_weight = (
            25 if metrics["observation_reliable"]
            else 12
        )

        score = (
            views_scores[i] * 30
            + velocity_scores[i] * velocity_weight
            + engagement_scores[i] * 20
            + freshness * 15
            + growth_scores[i] * 10
        )

        # تخفيض للمحتوى الذي يحمل مؤشرات واضحة لمواد محمية.
        # هذا مؤشر أولي وليس فحصاً قانونياً للمحتوى.
        if metrics["copyright_risk"]:
            score -= 25

        if metrics["category"] == "music":
            score -= 10

        if metrics["category"] == "film_tv":
            score -= 10

        item["score"] = round(
            max(0, min(score, 100)), 2
        )

    # تجميع النتائج حسب التصنيف.
    groups = {}

    for item in analyzed:
        category = item["metrics"]["category"]

        groups.setdefault(
            category, []
        ).append(item)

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

        # تقليل تأثير التصنيفات التي تعتمد على عينة صغيرة.
        prior_score = 40
        prior_strength = 5

        adjusted_score = (
            average_score * sample_count
            + prior_score * prior_strength
        ) / (sample_count + prior_strength)

        reliable_count = sum(
            1 for item in items
            if item["metrics"]["observation_reliable"]
        )

        category_results.append({
            "category": category,
            "score": round(adjusted_score, 2),
            "raw_score": round(average_score, 2),
            "video_count": sample_count,
            "reliable_observations": reliable_count,
            "ideas": IDEAS[category],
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
                    "views_per_hour": item["metrics"]["velocity"],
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
        1 for item in analyzed
        if item["metrics"]["observation_reliable"]
    )

    result = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "videos_analyzed": len(videos),

        "reliable_observations": reliable_total,

        "warning": (
            "التقييم تقديري ويعتمد على بيانات الفيديوهات المتاحة "
            "وكلمات مفتاحية للتصنيف. سرعة المشاهدات لا تعتبر موثوقة "
            "إلا إذا كانت فترة الرصد ساعة واحدة على الأقل. "
            "مؤشرات حقوق النشر أولية ولا تثبت وجود مخالفة."
        ),

        "ranked_categories": category_results,

        "recommended_category": (
            category_results[0]["category"]
            if category_results else None
        )
    }

    REPORTS.mkdir(
        parents=True,
        exist_ok=True
    )

    output = REPORTS / "selected_ideas.json"

    output.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print("\n===== YOUTUBE CONTENT ANALYSIS =====")

    print(f"Videos analyzed: {len(videos)}")

    print(
        f"Reliable observations: {reliable_total}"
    )

    for rank, category in enumerate(
        category_results, 1
    ):
        print(
            f"\n{rank}. {category['category']} "
            f"| Score: {category['score']}"
        )

        print(
            f"Videos: {category['video_count']}"
        )

        print(
            "Reliable observations:",
            category["reliable_observations"]
        )

        for idea in category["ideas"]:
            print(f" - {idea}")

    print(
        "\nRecommended:",
        result["recommended_category"]
    )

    print("Saved:", output)


if __name__ == "__main__":
    main()
