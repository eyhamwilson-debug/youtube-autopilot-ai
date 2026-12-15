
from pathlib import Path

from src.gameplay.gameplay_matcher import find_matching_clips


def analyze_gameplay_library(game):
    clips = find_matching_clips(game)

    report = {
        "game": game,
        "total_verified_clips": len(clips),
        "scene_types": {},
        "sources": {
            "original": 0,
            "licensed": 0
        }
    }

    for clip in clips:
        scene_type = clip["scene_type"]
        source = clip["source"]

        report["scene_types"][scene_type] = (
            report["scene_types"].get(scene_type, 0) + 1
        )

        if source in report["sources"]:
            report["sources"][source] += 1

    return report


if __name__ == "__main__":
    result = analyze_gameplay_library("GTA V")

    print("Gameplay Library Analysis")
    print("-------------------------")
    print("Game:", result["game"])
    print("Verified clips:", result["total_verified_clips"])
    print("Scene types:", result["scene_types"])
    print("Sources:", result["sources"])
