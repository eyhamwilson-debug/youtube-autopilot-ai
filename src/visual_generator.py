
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
AUDIO_DIR = REPORTS / "audio"
STOCK_DIR = REPORTS / "stock"
FRAMES_DIR = REPORTS / "visuals"
SEGMENTS_DIR = REPORTS / "segments"

PLAN_FILE = REPORTS / "video_plan.json"
MANIFEST_FILE = STOCK_DIR / "manifest.json"
OUTPUT_VIDEO = REPORTS / "video.mp4"

WIDTH = 1280
HEIGHT = 720
FPS = 30

FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
]


def run_command(command):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=900
    )

    if result.returncode != 0:
        raise RuntimeError(
            "FFmpeg failed:\n" + result.stderr[-5000:]
        )


def get_font(size):
    for path in FONT_PATHS:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)

    return ImageFont.load_default()


def load_json(path, default):
    if not path.exists():
        return default

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def wrap_text(draw, text, font, max_width):
    words = str(text).split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()
        box = draw.textbbox((0, 0), candidate, font=font)

        if box[2] - box[0] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def create_overlay(scene, index, total):
    image = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    title = (
        scene.get("heading")
        or scene.get("title")
        or f"Scene {index}"
    )

    narration = scene.get("narration", "")

    # Dark transparent title panel
    draw.rounded_rectangle(
        (55, 65, 1225, 250),
        radius=22,
        fill=(0, 0, 0, 155)
    )

    small_font = get_font(24)
    title_font = get_font(48)
    body_font = get_font(25)

    draw.text(
        (85, 85),
        f"DOCUMENTARY  |  {index:02d}/{total:02d}",
        font=small_font,
        fill=(90, 225, 220, 255)
    )

    title_lines = wrap_text(
        draw, title, title_font, 1080
    )

    y = 125

    for line in title_lines[:2]:
        draw.text(
            (85, y),
            line,
            font=title_font,
            fill=(255, 255, 255, 255),
            stroke_width=1,
            stroke_fill=(0, 0, 0, 180)
        )
        y += 57

    # Bottom caption panel
    draw.rounded_rectangle(
        (55, 570, 1225, 665),
        radius=18,
        fill=(0, 0, 0, 165)
    )

    body_lines = wrap_text(
        draw, narration, body_font, 1080
    )

    y = 592

    for line in body_lines[:2]:
        draw.text(
            (85, y),
            line,
            font=body_font,
            fill=(245, 245, 245, 255)
        )
        y += 32

    return image


def make_segment(video_file, audio_file, overlay_file, output_file):
    # Normalize the stock clip, add a subtle zoom,
    # apply the text overlay and use the scene narration.
    filter_complex = (
        "[0:v]"
        "scale=1920:1080:force_original_aspect_ratio=increase,"
        "crop=1920:1080,"
        "zoompan=z='min(zoom+0.0005,1.08)':"
        "d=1:s=1280x720:fps=30,"
        "setsar=1,"
        "format=yuv420p[background];"
        "[background][2:v]"
        "overlay=0:0:format=auto,"
        "format=yuv420p[outv]"
    )

    run_command([
        "ffmpeg",
        "-y",
        "-i", str(video_file),
        "-i", str(audio_file),
        "-loop", "1",
        "-i", str(overlay_file),
        "-filter_complex", filter_complex,
        "-map", "[outv]",
        "-map", "1:a",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "160k",
        "-shortest",
        "-movflags", "+faststart",
        str(output_file)
    ])


def main():
    plan = load_json(PLAN_FILE, {})
    scenes = plan.get("video", {}).get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found.")

    manifest = load_json(MANIFEST_FILE, [])

    footage = {
        item["scene"]: ROOT / item["file"]
        for item in manifest
        if item.get("scene") and item.get("file")
    }

    if not footage:
        raise RuntimeError(
            "No Pixabay footage found. Run stock_footage.py first."
        )

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    SEGMENTS_DIR.mkdir(parents=True, exist_ok=True)

    segments = []

    for index, scene in enumerate(scenes, start=1):
        video_file = footage.get(index)

        if not video_file or not video_file.exists():
            print(
                f"Skipping scene {index}: no downloaded footage."
            )
            continue

        audio_file = AUDIO_DIR / f"scene_{index:02d}.mp3"

        if not audio_file.exists():
            raise FileNotFoundError(
                f"Missing audio: {audio_file}"
            )

        overlay_file = FRAMES_DIR / f"scene_{index:02d}.png"
        segment_file = SEGMENTS_DIR / f"scene_{index:02d}.mp4"

        overlay = create_overlay(scene, index, len(scenes))
        overlay.save(overlay_file)

        print(f"Rendering stock footage scene {index}")

        make_segment(
            video_file,
            audio_file,
            overlay_file,
            segment_file
        )

        segments.append(segment_file)

    if not segments:
        raise RuntimeError("No video segments were rendered.")

    concat_file = SEGMENTS_DIR / "concat.txt"

    with concat_file.open("w", encoding="utf-8") as file:
        for segment in segments:
            file.write(f"file '{segment.as_posix()}'\n")

    print("Combining final video...")

    run_command([
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        "-movflags", "+faststart",
        str(OUTPUT_VIDEO)
    ])

    plan.setdefault("production", {})
    plan["production"]["visuals_created"] = True
    plan["production"]["video_rendered"] = True
    plan["production"]["video_file"] = "reports/video.mp4"
    plan["production"]["stock_footage_used"] = len(segments)
    plan["production"]["uploaded"] = False

    with PLAN_FILE.open("w", encoding="utf-8") as file:
        json.dump(plan, file, ensure_ascii=False, indent=2)

    print("VIDEO CREATED:", OUTPUT_VIDEO)
    print("Stock footage scenes:", len(segments))


if __name__ == "__main__":
    main()
