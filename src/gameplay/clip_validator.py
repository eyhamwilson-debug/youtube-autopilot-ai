
import json
from pathlib import Path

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
        raise ValueError("Verified clips must remain required.")

    if not clip.get("verified", False):
        return False, "Clip is not verified."

    if clip.get("scene_type") not in scene_data["scene_types"]:
        return False, "Unknown scene type."

    source = clip.get("source")

    if source not in config["sources_priority"]:
        return False, "Unsupported gameplay source."

    file_path = clip.get("file", "")
    path = (ROOT / file_path).resolve()

    if not path.is_relative_to(ROOT) or not path.is_file():
        return False, "Video file does not exist or path is invalid."

    if path.suffix.lower() not in config["supported_formats"]:
        return False, "Unsupported video format."

    return True, "Clip passed validation."


if __name__ == "__main__":
    print("Gameplay clip validator is ready.")
