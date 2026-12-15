
import json
from pathlib import Path

LIBRARY_FILE = Path("data/gameplay_library.json")


def load_library():
    if not LIBRARY_FILE.exists():
        raise FileNotFoundError("Gameplay library not found.")

    with LIBRARY_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def find_matching_clips(game, scene_type=None, source=None):
    library = load_library()
    matches = []

    for clip in library.get("clips", []):
        if clip.get("game", "").lower() != game.lower():
            continue

        if scene_type and clip.get("scene_type") != scene_type:
            continue

        if source and clip.get("source") != source:
            continue

        if not clip.get("verified", False):
            continue

        if not clip.get("file"):
            continue

        matches.append(clip)

    return matches


def choose_clip(game, scene_type=None):
    # Prefer original gameplay first.
    original = find_matching_clips(
        game,
        scene_type,
        source="original"
    )

    if original:
        return original[0]

    # Use licensed gameplay as fallback.
    licensed = find_matching_clips(
        game,
        scene_type,
        source="licensed"
    )

    if licensed:
        return licensed[0]

    return None


if __name__ == "__main__":
    clip = choose_clip("GTA V", "action")

    if clip:
        print("Matching gameplay found:")
        print(json.dumps(clip, ensure_ascii=False, indent=2))
    else:
        print("No verified gameplay found.")
