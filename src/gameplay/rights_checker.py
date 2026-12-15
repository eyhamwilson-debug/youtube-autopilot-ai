
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def verify_clip(clip):
    """
    Check local file existence and declared usage rights.
    License claims must be reviewed manually.
    """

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
        required_fields = [
            "license_url",
            "license_name"
        ]

        for field in required_fields:
            if not clip.get(field):
                return False, f"Missing {field}."

        if not clip.get("rights_confirmed", False):
            return False, "License terms have not been reviewed."

        if not clip.get("commercial_use_allowed", False):
            return False, "Commercial usage permission not confirmed."

        if clip.get("attribution_required", False):
            if not clip.get("attribution_text"):
                return False, "Required attribution text is missing."

    else:
        return False, "Unknown gameplay source."

    return True, "File and declared rights checks passed."


if __name__ == "__main__":
    print("Gameplay rights checker is ready.")
