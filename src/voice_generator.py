
import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts

REPORTS = Path("reports")
PLAN_FILE = REPORTS / "video_plan.json"
AUDIO_DIR = REPORTS / "audio"

VOICES = {
    "tr": "tr-TR-AhmetNeural",
    "en": "en-US-GuyNeural",
    "ar": "ar-SA-HamedNeural",
}


async def generate_audio(text, voice, output):
    communicator = edge_tts.Communicate(
        text=text,
        voice=voice
    )
    await communicator.save(str(output))


async def main():
    if not PLAN_FILE.exists():
        raise FileNotFoundError("video_plan.json not found.")

    with PLAN_FILE.open("r", encoding="utf-8") as file:
        plan = json.load(file)

    language = plan.get("language", "tr")
    voice = VOICES.get(language)

    if not voice:
        raise ValueError(f"No voice configured for language: {language}")

    scenes = plan.get("video", {}).get("scenes", [])

    if not scenes:
        raise ValueError("No script scenes found.")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    generated_files = []

    for scene in scenes:
        number = scene["scene"]
        narration = scene["narration"]

        output = AUDIO_DIR / f"scene_{number:02d}.mp3"

        print(f"Generating audio for scene {number}...")

        await generate_audio(narration, voice, output)

        generated_files.append(output)

    concat_file = AUDIO_DIR / "audio_list.txt"

    with concat_file.open("w", encoding="utf-8") as file:
        for audio_file in generated_files:
            file.write(f"file '{audio_file.name}'\n")

    final_audio = AUDIO_DIR / "narration.mp3"

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-c:a", "libmp3lame",
            "-q:a", "3",
            str(final_audio),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    plan["production"]["voiceover_created"] = True
    plan["production"]["audio_file"] = str(final_audio)
    plan["production"]["voice"] = voice

    with PLAN_FILE.open("w", encoding="utf-8") as file:
        json.dump(plan, file, ensure_ascii=False, indent=2)

    print("Voiceover generated successfully.")
    print("Audio:", final_audio)


if __name__ == "__main__":
    asyncio.run(main())
