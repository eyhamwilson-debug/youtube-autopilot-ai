
import json
from pathlib import Path

from src.gameplay.gameplay_matcher import choose_clip
from src.gameplay.clip_analyzer import analyze_gameplay_library

ROOT = Path(__file__).resolve().parents[2]


def main():
    print("Testing Gameplay Engine...")

    required_files = [
        ROOT / "data/gameplay_library.json",
        ROOT / "src/gameplay/gameplay_config.json",
        ROOT / "src/gameplay/scene_types.json"
    ]

    for path in required_files:
        if not path.exists():
            raise FileNotFoundError(f"Missing file: {path}")

        with path.open("r", encoding="utf-8") as file:
            json.load(file)

        print("Valid:", path)

    report = analyze_gameplay_library("GTA V")

    assert report["total_verified_clips"] >= 0
    assert report["sources"]["original"] >= 0
    assert report["sources"]["licensed"] >= 0

    print("Library analysis passed.")
    print("Verified clips:", report["total_verified_clips"])

    clip = choose_clip("GTA V")

    if clip:
        print("Selected:", clip["file"])
    else:
        print("No verified gameplay available.")

    print("All tests completed successfully.")


if __name__ == "__main__":
    main()
