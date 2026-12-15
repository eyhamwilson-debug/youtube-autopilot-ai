
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def get_video_metadata(file_path):
    path = (ROOT / file_path).resolve()

    if not path.is_relative_to(ROOT) or not path.is_file():
        raise FileNotFoundError("Video file not found or invalid.")

    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries",
            "format=duration:stream=width,height",
            "-of", "json",
            str(path)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    data = json.loads(result.stdout)

    duration = float(data["format"]["duration"])

    video_stream = next(
        (
            stream for stream in data.get("streams", [])
            if "width" in stream and "height" in stream
        ),
        None
    )

    if not video_stream:
        raise ValueError("No video stream found.")

    return {
        "duration": duration,
        "width": video_stream["width"],
        "height": video_stream["height"]
    }


if __name__ == "__main__":
    print("Video metadata reader is ready.")
