
from src.gameplay.gameplay_matcher import (
    find_matching_clips,
    choose_clip
)


def main():
    print("Testing Gameplay Library...")

    matches = find_matching_clips("GTA V")

    print("Matching clips:", len(matches))

    clip = choose_clip("GTA V")

    if clip:
        print("Selected clip:", clip["file"])
        print("Source:", clip["source"])
    else:
        print("No verified GTA V gameplay found.")

    print("Test completed.")


if __name__ == "__main__":
    main()
