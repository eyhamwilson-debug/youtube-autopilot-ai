
import json
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
AUDIO_DIR = REPORTS / "audio"
FRAMES_DIR = REPORTS / "visuals"
SEGMENTS_DIR = REPORTS / "segments"

PLAN_FILE = REPORTS / "video_plan.json"
OUTPUT_VIDEO = REPORTS / "video.mp4"

WIDTH = 1280
HEIGHT = 720
FPS = 30

FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
]


def get_font(size):
    for path in FONT_PATHS:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)

    return ImageFont.load_default()


def get_text(scene, keys, fallback=""):
    for key in keys:
        value = scene.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return fallback


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        test = f"{current} {word}".strip()
        box = draw.textbbox((0, 0), test, font=font)

        if box[2] - box[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def draw_scene(scene, index, total):
    image = Image.new("RGB", (WIDTH, HEIGHT), (5, 12, 24))
    draw = ImageDraw.Draw(image)

    # Dark cinematic background
    for y in range(HEIGHT):
        shade = int(10 + (y / HEIGHT) * 17)
        draw.line(
            (0, y, WIDTH, y),
            fill=(5, shade, shade + 13)
        )

    # Abstract original graphic elements
    draw.ellipse(
        (850, -180, 1450, 420),
        fill=(12, 47, 68)
    )
    draw.ellipse(
        (950, 390, 1450, 900),
        fill=(10, 31, 49)
    )
    draw.rectangle(
        (0, 0, 14, HEIGHT),
        fill=(35, 190, 190)
    )

    # Scene information
    title = get_text(
        scene,
        ["title", "heading", "scene_title"],
        f"SAHNE {index}"
    )

    narration = get_text(
        scene,
        ["narration", "voiceover", "text", "script", "content"],
        "Bu bölümde önemli bilgiler ele alınıyor."
    )

    small_font = get_font(25)
    title_font = get_font(54)
    body_font = get_font(32)

    draw.text(
        (90, 65),
        "YOUTUBE AI STUDIO",
        font=small_font,
        fill=(90, 210, 210)
    )

    draw.text(
        (90, 115),
        f"SAHNE {index:02d} / {total:02d}",
        font=small_font,
        fill=(160, 180, 195)
    )

    # Title
    title_lines = wrap_text(draw, title, title_font, 1050)
    y = 220

    for line in title_lines[:2]:
        draw.text(
            (90, y),
            line,
            font=title_font,
            fill=(245, 249, 252)
        )
        y += 75

    # Narration excerpt
    body_lines = wrap_text(draw, narration, body_font, 1030)
    y += 35

    for line in body_lines[:5]:
        draw.text(
            (95, y),
            line,
            font=body_font,
            fill=(190, 205, 216)
        )
        y += 48

    # Footer
    draw.line(
        (90, 635, 1190, 635),
        fill=(50, 95, 110),
        width=2
    )

    draw.text(
        (90, 655),
        "ORIGINAL VISUALS",
        font=small_font,
        fill=(100, 160, 175)
    )

    progress_width = int(1100 * index / total)
    draw.rounded_rectangle(
        (90, 700, 1190, 708),
        radius=4,
        fill=(35, 55, 68)
    )
    draw.rounded_rectangle(
        (90, 700, 90 + progress_width, 708),
        radius=4,
        fill=(35, 190, 190)
    )

    return image


def run_command(command):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=600
    )

    if result.returncode != 0:
        raise RuntimeError(
            "FFmpeg command failed:\n" + result.stderr[-4000:]
        )


def main():
    if not PLAN_FILE.exists():
        raise FileNotFoundError(f"Missing file: {PLAN_FILE}")

    with PLAN_FILE.open("r", encoding="utf-8") as file:
        plan = json.load(file)

    scenes = plan.get("video", {}).get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found in video_plan.json")

    if not (AUDIO_DIR / "narration.mp3").exists():
        raise FileNotFoundError("Narration audio was not found.")

    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    SEGMENTS_DIR.mkdir(parents=True, exist_ok=True)

    segment_files = []

    for index, scene in enumerate(scenes, start=1):
        audio_file = AUDIO_DIR / f"scene_{index:02d}.mp3"

        if not audio_file.exists():
            raise FileNotFoundError(
                f"Missing scene audio: {audio_file}"
            )

        image_file = FRAMES_DIR / f"scene_{index:02d}.png"
        segment_file = SEGMENTS_DIR / f"scene_{index:02d}.mp4"

        image = draw_scene(scene, index, len(scenes))
        image.save(image_file, quality=95)

        print(f"Rendering scene {index}/{len(scenes)}")

        run_command([
            "ffmpeg",
            "-y",
            "-loop", "1",
            "-framerate", str(FPS),
            "-i", str(image_file),
            "-i", str(audio_file),
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-tune", "stillimage",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "160k",
            "-shortest",
            "-movflags", "+faststart",
            str(segment_file)
        ])

        segment_files.append(segment_file)

    concat_file = SEGMENTS_DIR / "concat.txt"

    with concat_file.open("w", encoding="utf-8") as file:
        for segment in segment_files:
            file.write(f"file '{segment.as_posix()}'\n")

    print("Joining all scenes...")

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

    plan["production"] = plan.get("production", {})
    plan["production"]["visuals_created"] = True
    plan["production"]["video_rendered"] = True
    plan["production"]["video_file"] = str(OUTPUT_VIDEO.relative_to(ROOT))
    plan["production"]["uploaded"] = False

    with PLAN_FILE.open("w", encoding="utf-8") as file:
        json.dump(plan, file, ensure_ascii=False, indent=2)

    print(f"VIDEO CREATED: {OUTPUT_VIDEO}")


if __name__ == "__main__":
    main()
