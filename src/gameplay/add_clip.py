
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIBRARY_FILE = ROOT / "data" / "gameplay_library.json"


def load_library():
    LIBRARY_FILE.parent.mkdir(parents=True, exist_ok=True)

    if not LIBRARY_FILE.exists():
        return {"version": 1, "clips": []}

    with LIBRARY_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_library(library):
    with LIBRARY_FILE.open("w", encoding="utf-8") as file:
        json.dump(library, file, ensure_ascii=False, indent=2)


def add_clip(clip):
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
        license_fields = [
            "license_url",
            "license_name"
        ]

        for field in license_fields:
            if not clip.get(field):
                raise ValueError(f"Licensed clips require {field}.")

    library = load_library()

    new_path = Path(clip["file"]).as_posix().casefold()

    for existing in library.get("clips", []):
        existing_path = Path(
            existing.get("file", "")
        ).as_posix().casefold()

        if existing_path == new_path:
            raise ValueError("This gameplay file is already registered.")

    new_clip = dict(clip)
    new_clip["verified"] = False

    library["clips"].append(new_clip)
    save_library(library)

    print("Gameplay clip added successfully.")
    print("Game:", new_clip["game"])
    print("Source:", new_clip["source"])


if __name__ == "__main__":
    print("Gameplay clip manager is ready.")
