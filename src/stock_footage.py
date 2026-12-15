
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
DATA = ROOT / "data"
STOCK_DIR = REPORTS / "stock"

PLAN_FILE = REPORTS / "video_plan.json"
CACHE_FILE = DATA / "pixabay_cache.json"
MANIFEST_FILE = STOCK_DIR / "manifest.json"

API_URL = "https://pixabay.com/api/videos/"
MAX_DOWNLOAD_MB = 50
CACHE_HOURS = 24


def load_json(path, default):
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def make_query(topic, scene):
    heading = scene.get("heading", "")
    narration = scene.get("narration", "")

    text = f"{topic} {heading} {narration[:100]}"
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[^\w\s-]", " ", text)
    words = text.split()

    # Keep the query short and avoid generic narration words.
    stopwords = {
        "today", "about", "important", "details", "background",
        "introduction", "conclusion", "hakkında", "bugün",
        "önemli", "ayrıntılar", "birlikte", "inceleyelim"
    }

    useful = [w for w in words if w.lower() not in stopwords]
    return " ".join(useful[:8])[:100].strip() or topic[:100]


def search_videos(query, language, api_key, cache):
    cache_key = f"{language}:{query.lower()}"
    cached = cache.get(cache_key)

    if cached:
        age = time.time() - cached.get("saved_at", 0)
        if age < CACHE_HOURS * 3600:
            print("Using cached Pixabay search:", query)
            return cached.get("data", {}).get("hits", [])

    params = {
        "key": api_key,
        "q": query,
        "lang": language,
        "video_type": "film",
        "safesearch": "true",
        "order": "popular",
        "per_page": 10,
        "min_width": 640,
    }

    url = API_URL + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "YouTubeAutopilot/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        raise RuntimeError(
            "Pixabay search failed. Check the API key and API availability."
        )

    cache[cache_key] = {
        "saved_at": time.time(),
        "data": data,
    }

    return data.get("hits", [])


def choose_video(hit):
    videos = hit.get("videos", {})

    for quality in ("medium", "small", "tiny"):
        item = videos.get(quality, {})
        if item.get("url"):
            return item

    return None


def download_video(url, destination):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "YouTubeAutopilot/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            size = int(response.headers.get("Content-Length", 0))

            if size > MAX_DOWNLOAD_MB * 1024 * 1024:
                raise RuntimeError("Video exceeds the download size limit.")

            total = 0

            with destination.open("wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break

                    total += len(chunk)

                    if total > MAX_DOWNLOAD_MB * 1024 * 1024:
                        raise RuntimeError("Video exceeded the size limit.")

                    output.write(chunk)

    except Exception:
        destination.unlink(missing_ok=True)
        raise RuntimeError("Could not download the selected Pixabay video.")


def main():
    api_key = os.environ.get("PIXABAY_API_KEY")

    if not api_key:
        raise RuntimeError("PIXABAY_API_KEY secret is missing.")

    plan = load_json(PLAN_FILE, {})
    scenes = plan.get("video", {}).get("scenes", [])

    if not scenes:
        raise RuntimeError("No scenes found in video_plan.json.")

    topic = plan.get("topic", "documentary")
    language = plan.get("language", "en")

    cache = load_json(CACHE_FILE, {})
    STOCK_DIR.mkdir(parents=True, exist_ok=True)

    manifest = []

    for index, scene in enumerate(scenes, start=1):
        query = make_query(topic, scene)
        print(f"Searching Pixabay for scene {index}: {query}")

        hits = search_videos(query, language, api_key, cache)

        if not hits:
            print(f"No matching stock video for scene {index}.")
            continue

        selected = None

        for hit in hits:
            candidate = choose_video(hit)
            if candidate:
                selected = (hit, candidate)
                break

        if not selected:
            print(f"No downloadable video for scene {index}.")
            continue

        hit, video = selected
        destination = STOCK_DIR / f"scene_{index:02d}.mp4"

        download_video(video["url"], destination)

        manifest.append({
            "scene": index,
            "query": query,
            "file": str(destination.relative_to(ROOT)),
            "pixabay_id": hit.get("id"),
            "source_page": hit.get("pageURL"),
            "creator": hit.get("user"),
            "tags": hit.get("tags"),
            "duration": hit.get("duration"),
            "width": video.get("width"),
            "height": video.get("height"),
        })

        print(f"Downloaded scene {index}: {destination.name}")

    save_json(CACHE_FILE, cache)
    save_json(MANIFEST_FILE, manifest)

    print("Pixabay footage search completed.")
    print("Downloaded clips:", len(manifest))
    print("Manifest:", MANIFEST_FILE)

    if not manifest:
        raise RuntimeError("No stock footage was downloaded.")


if __name__ == "__main__":
    main()
