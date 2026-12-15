
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIBRARY_FILE = ROOT / "data" / "gameplay_library.json"


def load_library():
    if not LIBRARY_FILE.exists():
        return {"version": 1, "clips": []}

    with LIBRARY_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_library(library):
    LIBRARY_FILE.parent.mkdir(parents=True, exist_ok=True)

    with LIBRARY_FILE.open("w", encoding="utf-8") as file:
        json.dump(library, file, ensure_ascii=False, indent=2)


def add_licensed_clip(
    game,
    file,
    scene_type,
    creator,
    license_name,
    license_url,
    rights_confirmed=False
):
    if not all([
        game,
        file,
        scene_type,
        creator,
        license_name,
        license_url
    ]):
        raise ValueError("All clip details are required.")

    library = load_library()

    for clip in library["clips"]:
        if clip.get("file") == file:
            raise ValueError("This file is already registered.")

    clip = {
        "game": game,
        "file": file,
        "scene_type": scene_type,
        "source": "licensed",
        "creator": creator,
        "license_name": license_name,
        "license_url": license_url,
        "rights_confirmed": rights_confirmed,
        "verified": False
    }

    library["clips"].append(clip)
    save_library(library)

    print("Licensed gameplay clip registered.")
    print("Game:", game)
    print("Creator:", creator)


if __name__ == "__main__":
    print("Licensed clip manager is ready.")
