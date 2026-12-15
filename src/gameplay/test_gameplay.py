
import json
from pathlib import Path

from src.gameplay.gameplay_matcher import choose_clip
from src.gameplay.clip_validator import validate_clip

ROOT = Path(__file__).resolve().parents[2]


def main():
    print("Testing Gameplay Engine...")

    # Test configuration files
    config = ROOT / "src/gameplay/gameplay_config.json"
    scene_types = ROOT / "src/gameplay/scene_types.json"
    library = ROOT / "data/gameplay_library.json"

    for path in [config, scene_types, library]:
        if not path.exists():
            raise FileNotFoundError(f"Missing file: {path}")

        with path.open("r", encoding="utf-8") as file:
            json.load(file)

        print("Valid:", path)

    # Test rejection of an unverified clip
    invalid_clip = {
        "game": "GTA V",
        "file": "assets/original/missing.mp4",
        "scene_type": "action",
        "source": "original",
        "verified": False
    }

    valid, message = validate_clip(invalid_clip)

    assert not valid, "Unverified clip was incorrectly accepted."

    print("Unverified clip rejected:", message)

    # Test matching engine with current library
    clip = choose_clip("GTA V")

    if clip:
        print("Verified clip:", clip["file"])
    else:
        print("No verified GTA V clips available.")

    print("All gameplay tests passed.")


if __name__ == "__main__":
    main()
