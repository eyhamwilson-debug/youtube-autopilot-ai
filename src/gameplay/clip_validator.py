
import json
from pathlib import Path

from src.gameplay.video_metadata import get_video_metadata

ROOT = Path(__file__).resolve().parents[2]

CONFIG_FILE = ROOT / "src/gameplay/gameplay_config.json"
TYPES_FILE = ROOT / "src/gameplay/scene_types.json"


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_clip(clip):
    config = load_json(CONFIG_FILE)
    scene_data = load_json(TYPES_FILE)

    if not config.get("require_verified_clips", True):
        return False, "Verified clips must remain required."

    if not clip.get("verified", False):
        return False, "Clip is not verified."

    if clip.get("scene_type") not in scene_data["scene_types"]:
        return False, "Unknown scene type."

    if clip.get("source") not in config["sources_priority"]:
        return False, "Unsupported gameplay source."

    try:
        metadata = get_video_metadata(clip.get("file", ""))
    except Exception as error:
        return False, f"Video metadata check failed: {error}"

    duration = metadata["duration"]

    if duration < config["minimum_clip_duration"]:
        return False, "Video is too short."

    if duration > config["maximum_clip_duration"]:
        return False, "Video is too long."

    return True, "Clip passed all validation checks."


if __name__ == "__main__":
    print("Gameplay clip validator is ready.")
