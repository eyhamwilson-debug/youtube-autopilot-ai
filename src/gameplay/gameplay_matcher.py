
import json
from pathlib import Path

from src.gameplay.rights_checker import verify_clip
from src.gameplay.clip_validator import validate_clip

ROOT = Path(__file__).resolve().parents[2]
LIBRARY_FILE = ROOT / "data" / "gameplay_library.json"


def load_library():
    with LIBRARY_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_library(library):
    with LIBRARY_FILE.open("w", encoding="utf-8") as file:
        json.dump(library, file, ensure_ascii=False, indent=2)


def find_matching_clips(game, scene_type=None, source=None):
    library = load_library()
    matches = []
    changed = False

    for clip in library.get("clips", []):
        if clip.get("game", "").casefold() != game.casefold():
            continue

        if scene_type and clip.get("scene_type") != scene_type:
            continue

        if source and clip.get("source") != source:
            continue

        rights_ok, rights_message = verify_clip(clip)
        format_ok, format_message = validate_clip(clip)

        valid = rights_ok and format_ok

        message = (
            rights_message if not rights_ok
            else format_message
        )

        if clip.get("verified") != valid:
            changed = True

        if clip.get("verification_message") != message:
            changed = True

        clip["verified"] = valid
        clip["verification_message"] = message

        if valid:
            matches.append(clip)

    if changed:
        save_library(library)

    return matches


def choose_clip(game, scene_type=None):
    for source in ["original", "licensed"]:
        matches = find_matching_clips(
            game,
            scene_type,
            source
        )

        if matches:
            return matches[0]

    return None


if __name__ == "__main__":
    clip = choose_clip("GTA V", "action")

    if clip:
        print("Verified gameplay found:", clip["file"])
    else:
        print("No suitable verified gameplay found.")
