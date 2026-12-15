
import json
from pathlib import Path

LIBRARY_FILE = Path("data/gameplay_library.json")


def load_library():
    LIBRARY_FILE.parent.mkdir(parents=True, exist_ok=True)

    if not LIBRARY_FILE.exists():
        return {"version": 1, "clips": []}

    with LIBRARY_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def add_clip(clip):
    library = load_library()

    required = [
        "game",
        "file",
        "scene_type",
        "source"
    ]

    for field in required:
        if not clip.get(field):
            raise ValueError(f"Missing required field: {field}")

    if clip["source"] not in ["original", "licensed"]:
        raise ValueError("Source must be original or licensed.")

    if clip["source"] == "licensed":
        if not clip.get("license_url"):
            raise ValueError("Licensed clips require a license URL.")

    clip["verified"] = False

    library["clips"].append(clip)

    with LIBRARY_FILE.open("w", encoding="utf-8") as file:
        json.dump(library, file, ensure_ascii=False, indent=2)

    print("Gameplay clip added successfully.")
    print("Game:", clip["game"])
    print("Source:", clip["source"])


if __name__ == "__main__":
    example_clip = {
        "game": "GTA V",
        "file": "assets/original/gta5_drive.mp4",
        "scene_type": "driving",
        "source": "original",
        "creator": "You",
        "license_url": "",
        "verified": False
    }

    add_clip(example_clip)
