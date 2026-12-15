
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def verify_clip(clip):
    """
    Verify that a gameplay clip has a real local file
    and sufficient rights information.
    """

    clip["verified"] = False

    file_path = clip.get("file", "").strip()

    if not file_path:
        return False, "Missing video file path."

    path = (PROJECT_ROOT / file_path).resolve()

    if not path.is_relative_to(PROJECT_ROOT):
        return False, "File path is outside the project."

    if not path.is_file():
        return False, "Gameplay video file does not exist."

    source = clip.get("source")

    if source == "original":
        if not clip.get("recorded_by_you", False):
            return False, "Original recording ownership not confirmed."

    elif source == "licensed":
        if not clip.get("license_url"):
            return False, "Missing license URL."

        if not clip.get("license_name"):
            return False, "Missing license information."

        if not clip.get("rights_confirmed", False):
            return False, "License terms have not been reviewed."

    else:
        return False, "Unknown gameplay source."

    clip["verified"] = True
    return True, "Clip passed the metadata and file checks."


if __name__ == "__main__":
    print("Gameplay rights checker is ready.")
