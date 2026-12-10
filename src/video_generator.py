
import json
import random
import re
from datetime import datetime, timezone
from pathlib import Path

REPORTS = Path("reports")
INPUT_FILE = REPORTS / "selected_ideas.json"
OUTPUT_FILE = REPORTS / "video_plan.json"

LANGUAGES = {
    "ar": "العربية",
    "tr": "التركية",
    "en": "الإنجليزية",
}


def load_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            "selected_ideas.json not found. Run idea_selector.py first."
        )

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def choose_category(data):
    categories = data.get("ranked_categories", [])

    if not categories:
        raise ValueError("No ranked categories found.")

    return categories[0]


def choose_video(category):
    videos = category.get("top_videos", [])

    if not videos:
        videos = category.get("evidence", [])

    if not videos:
        return None

    return max(
        videos,
        key=lambda video: float(video.get("score", 0))
    )


def clean_title(title):
    title = re.sub(r"https?://\S+", "", str(title))
    title = re.sub(r"\s+", " ", title)
    return title.strip()


def build_script(topic, category, language):
    if language == "ar":
        sections = [
            {
                "scene": 1,
                "duration": 8,
                "heading": "المقدمة",
                "narration": (
                    f"هناك موضوع بدأ يجذب الانتباه مؤخراً: {topic}. "
                    "لكن ما الذي يجعله مثيراً للاهتمام؟"
                ),
            },
            {
                "scene": 2,
                "duration": 20,
                "heading": "شرح الموضوع",
                "narration": (
                    f"دعونا نفهم موضوع {topic} بشكل مبسط، "
                    "ونتعرف على أهم التفاصيل والسياق وراءه."
                ),
            },
            {
                "scene": 3,
                "duration": 20,
                "heading": "لماذا يتحدث الناس عنه؟",
                "narration": (
                    "الاهتمام بهذا الموضوع يعكس فضول الجمهور، "
                    "لكن من المهم التمييز بين المعلومات المؤكدة والتوقعات."
                ),
            },
            {
                "scene": 4,
                "duration": 12,
                "heading": "الخاتمة",
                "narration": (
                    "هذه كانت نظرتنا الأولية إلى الموضوع. "
                    "تابعونا لاكتشاف المزيد من القصص والمعلومات."
                ),
            },
        ]

    elif language == "tr":
        sections = [
            {
                "scene": 1,
                "duration": 8,
                "heading": "Giriş",
                "narration": (
                    f"Son zamanlarda dikkat çeken bir konu var: {topic}. "
                    "Peki bu konuyu ilginç yapan ne?"
                ),
            },
            {
                "scene": 2,
                "duration": 20,
                "heading": "Konuya genel bakış",
                "narration": (
                    f"Bugün {topic} konusunu basitçe inceleyecek "
                    "ve önemli ayrıntıları ele alacağız."
                ),
            },
            {
                "scene": 3,
                "duration": 20,
                "heading": "Neden ilgi görüyor?",
                "narration": (
                    "Bu konu insanların ilgisini çekiyor. "
                    "Ancak doğrulanmış bilgilerle tahminleri ayırmak önemli."
                ),
            },
            {
                "scene": 4,
                "duration": 12,
                "heading": "Sonuç",
                "narration": (
                    "Bugünkü incelememiz burada sona eriyor. "
                    "Yeni içerikler için bizi takip edin."
                ),
            },
        ]

    else:
        sections = [
            {
                "scene": 1,
                "duration": 8,
                "heading": "Introduction",
                "narration": (
                    f"One topic has been attracting attention recently: {topic}. "
                    "But what makes it interesting?"
                ),
            },
            {
                "scene": 2,
                "duration": 20,
                "heading": "Understanding the topic",
                "narration": (
                    f"Today, we are taking a closer look at {topic} "
                    "and exploring its key details."
                ),
            },
            {
                "scene": 3,
                "duration": 20,
                "heading": "Why people are interested",
                "narration": (
                    "This topic has captured public attention. "
                    "It is important to separate verified facts from speculation."
                ),
            },
            {
                "scene": 4,
                "duration": 12,
                "heading": "Conclusion",
                "narration": (
                    "That is our first look at this topic. "
                    "Follow for more stories and explanations."
                ),
            },
        ]

    return sections


def main():
    REPORTS.mkdir(exist_ok=True)

    data = load_data()
    category = choose_category(data)
    video = choose_video(category)

    if video is None:
        raise ValueError("No video evidence available for the selected category.")

    topic = clean_title(video.get("title", ""))

    if not topic:
        raise ValueError("Selected video has no usable title.")

    # Temporary language rule:
    # Türkiye is the current research region, so Turkish is the default.
    # A later milestone will compare language performance using real data.
    language = "tr"

    script = build_script(topic, category.get("category", "general"), language)

    plan = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "script_plan_created",
        "category": category.get("category", "general"),
        "language": language,
        "language_name": LANGUAGES[language],
        "topic": topic,
        "trend_reference": {
            "title": video.get("title"),
            "channel": video.get("channel"),
            "views": video.get("views"),
            "url": video.get("url"),
            "score": video.get("score"),
        },
        "video": {
            "format": "original_trend_explainer",
            "estimated_duration_seconds": sum(
                section["duration"] for section in script
            ),
            "scenes": script,
        },
        "production": {
            "script_created": True,
            "voiceover_created": False,
            "visuals_created": False,
            "video_rendered": False,
            "uploaded": False,
        },
        "warning": (
            "This is an initial script draft based on a trending topic. "
            "It is not a researched or fact-checked final video."
        ),
    }

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(plan, file, ensure_ascii=False, indent=2)

    print("Video plan created successfully.")
    print("Topic:", topic)
    print("Category:", plan["category"])
    print("Language:", plan["language_name"])
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
