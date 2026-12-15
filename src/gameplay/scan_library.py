
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIBRARY_FILE = ROOT / "data" / "gameplay_library.json"
ORIGINAL_DIR = ROOT / "assets" / "original"

SUPPORTED_FORMATS = {".mp4", ".mkv", ".mov", ".webm"}


def load_library():
    if LIBRARY_FILE.exists():
        with LIBRARY_FILE.open("r", encoding="utf-8") as file:
            return json.load(file)

    return {"version": 1, "clips": []}


def scan_library():
    library = load_library()
    known_files = {
        clip.get("file")
        for clip in library.get("clips", [])
    }

    added = 0

    ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)

    for video in ORIGINAL_DIR.rglob("*"):
        if not video.is_file():
            continue

        if video.suffix.lower() not in SUPPORTED_FORMATS:
            continue

        relative_path = video.relative_to(ROOT).as_posix()

        if relative_path in known_files:
            continue

        library["clips"].append({
            "game": "",
            "file": relative_path,
            "scene_type": "unknown",
            "source": "original",
            "creator": "You",
            "recorded_by_you": False,
            "verified": False
        })

        added += 1

    with LIBRARY_FILE.open("w", encoding="utf-8") as file:
        json.dump(library, file, ensure_ascii=False, indent=2)

    print("Gameplay scan completed.")
    print("New files discovered:", added)
    print("Total clips:", len(library["clips"]))


if __name__ == "__main__":
    scan_library()
