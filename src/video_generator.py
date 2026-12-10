
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPORTS = Path("reports")
INPUT_FILE = REPORTS / "selected_ideas.json"
OUTPUT_FILE = REPORTS / "video_plan.json"

LANGUAGES = {
    "tr": "التركية",
    "en": "الإنجليزية",
}


def load_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError("selected_ideas.json not found.")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def choose_category(data):
    categories = data.get("ranked_categories", [])

    if not categories:
        raise ValueError("No ranked categories found.")

    return categories[0]


def choose_video(category):
    videos = category.get("evidence", [])

    if not videos:
        raise ValueError("No trend evidence found.")

    return max(videos, key=lambda item: float(item.get("score", 0)))


def clean_title(title):
    title = str(title)

    removable = [
        r"\|\s*official trailer.*$",
        r"\|\s*official teaser.*$",
        r"\|\s*official video.*$",
        r"\|\s*trailer.*$",
        r"\|\s*teaser.*$",
        r"\s*official trailer.*$",
        r"\s*official teaser.*$",
    ]

    for pattern in removable:
        title = re.sub(pattern, "", title, flags=re.IGNORECASE)

    title = re.sub(r"https?://\S+", "", title)
    title = re.sub(r"\s+", " ", title)

    return title.strip(" |-")


def wikipedia_search(topic, language):
    query = urllib.parse.urlencode({
        "action": "query",
        "list": "search",
        "srsearch": topic,
        "format": "json",
        "srlimit": 3,
    })

    url = f"https://{language}.wikipedia.org/w/api.php?{query}"

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "YouTubeAutopilotResearch/1.0"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    results = data.get("query", {}).get("search", [])

    if not results:
        return None

    return results[0]["title"]


def wikipedia_extract(page_title, language):
    query = urllib.parse.urlencode({
        "action": "query",
        "prop": "extracts",
        "exintro": "1",
        "explaintext": "1",
        "titles": page_title,
        "format": "json",
    })

    url = f"https://{language}.wikipedia.org/w/api.php?{query}"

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "YouTubeAutopilotResearch/1.0"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    pages = data.get("query", {}).get("pages", {})

    for page in pages.values():
        extract = page.get("extract", "").strip()

        if len(extract) >= 250:
            return extract

    return None


def research_topic(topic):
    for language in ["tr", "en"]:
        try:
            page_title = wikipedia_search(topic, language)

            if not page_title:
                continue

            extract = wikipedia_extract(page_title, language)

            if extract:
                return {
                    "language": language,
                    "page_title": page_title,
                    "extract": extract,
                    "url": (
                        "https://"
                        + language
                        + ".wikipedia.org/wiki/"
                        + urllib.parse.quote(page_title.replace(" ", "_"))
                    ),
                }

        except Exception as error:
            print(f"Wikipedia {language} search failed: {error}")

    return None


def split_sentences(text):
    text = re.sub(r"\[\d+\]", "", text)
    text = re.sub(r"\s+", " ", text).strip()

    sentences = re.split(r"(?<=[.!?])\s+", text)

    return [
        sentence.strip()
        for sentence in sentences
        if len(sentence.strip()) > 35
    ]


def build_script(topic, research):
    language = research["language"]
    sentences = split_sentences(research["extract"])

    if len(sentences) < 2:
        raise ValueError("Research source does not contain enough information.")

    first = sentences[0]
    second = sentences[1]
    third = sentences[2] if len(sentences) > 2 else second
    fourth = sentences[3] if len(sentences) > 3 else third

    if language == "tr":
        return [
            {
                "scene": 1,
                "duration": 10,
                "heading": "Giriş",
                "narration": (
                    f"Bugün {topic} hakkında konuşacağız. "
                    "Bu konunun arka planını ve önemli ayrıntılarını "
                    "birlikte inceleyelim."
                ),
            },
            {
                "scene": 2,
                "duration": 20,
                "heading": "Konu hakkında",
                "narration": first + " " + second,
            },
            {
                "scene": 3,
                "duration": 20,
                "heading": "Önemli ayrıntılar",
                "narration": third + " " + fourth,
            },
            {
                "scene": 4,
                "duration": 10,
                "heading": "Sonuç",
                "narration": (
                    "Bugün öğrendiğimiz önemli bilgiler bunlardı. "
                    "Daha fazla içerik için bizi takip edin."
                ),
            },
        ]

    return [
        {
            "scene": 1,
            "duration": 10,
            "heading": "Introduction",
            "narration": (
                f"Today, we are exploring {topic}. "
                "Let's look at its background and important details."
            ),
        },
        {
            "scene": 2,
            "duration": 20,
            "heading": "Background",
            "narration": first + " " + second,
        },
        {
            "scene": 3,
            "duration": 20,
            "heading": "Important details",
            "narration": third + " " + fourth,
        },
        {
            "scene": 4,
            "duration": 10,
            "heading": "Conclusion",
            "narration": (
                "Those were the key facts from our research. "
                "Follow for more explanations and stories."
            ),
        },
    ]


def main():
    REPORTS.mkdir(exist_ok=True)

    data = load_data()
    category = choose_category(data)
    video = choose_video(category)

    topic = clean_title(video.get("title", ""))

    if not topic:
        raise ValueError("Selected topic has no usable title.")

    print("Selected topic:", topic)
    print("Researching topic...")

    research = research_topic(topic)

    if not research:
        raise RuntimeError(
            "No reliable research page found. "
            "Video plan was not created."
        )

    print("Research source:", research["url"])

    script = build_script(topic, research)

    language = research["language"]

    plan = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "researched_script_created",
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
        "research": {
            "source": "Wikipedia",
            "source_language": language,
            "page_title": research["page_title"],
            "source_url": research["url"],
            "source_extract": research["extract"],
        },
        "video": {
            "format": "researched_explainer",
            "estimated_duration_seconds": sum(
                scene["duration"] for scene in script
            ),
            "scenes": script,
        },
        "production": {
            "research_completed": True,
            "script_created": True,
            "voiceover_created": False,
            "visuals_created": False,
            "video_rendered": False,
            "uploaded": False,
        },
        "warning": (
            "Research is based on a Wikipedia introduction. "
            "Facts must be checked against additional sources "
            "before publishing."
        ),
    }

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(plan, file, ensure_ascii=False, indent=2)

    print("Research-backed video plan created.")
    print("Topic:", topic)
    print("Language:", LANGUAGES[language])
    print("Scenes:", len(script))
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
