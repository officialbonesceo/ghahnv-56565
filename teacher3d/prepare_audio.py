"""
Step 1 (runs OUTSIDE Blender).

For each lesson segment:
  - if "audio" exists, use it
  - else if "text" is given, make the voice with Edge TTS (needs internet, free)
Then run Rhubarb to get mouth cues, and write build/timeline.json for Blender.

Usage: python3 prepare_audio.py lessons/topic_demo.json
"""
import json
import os
import subprocess
import sys

from lipsync import cues_for


def make_tts(text, voice, out_path):
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    subprocess.run(
        ["edge-tts", "--voice", voice, "--text", text, "--write-media", out_path],
        check=True,
    )
    if not os.path.exists(out_path) or os.path.getsize(out_path) == 0:
        raise RuntimeError(f"TTS produced no audio for: {text[:40]}")
    return out_path


def main(lesson_path, build_dir="build"):
    with open(lesson_path, encoding="utf-8") as f:
        lesson = json.load(f)

    fps = lesson.get("fps", 30)
    voice = lesson.get("voice", "en-US-GuyNeural")
    os.makedirs(build_dir, exist_ok=True)

    timeline = {"title": lesson.get("title", "Lesson"), "fps": fps,
                "width": lesson.get("width", 1280), "height": lesson.get("height", 720),
                "board_text": lesson.get("board_text", lesson.get("title", "")),
                "segments": []}
    start_sec = 0.0

    for seg in lesson["segments"]:
        sid = seg["id"]
        audio = seg.get("audio")
        if not audio or not os.path.exists(audio):
            if "text" not in seg:
                raise SystemExit(f"Segment '{sid}': no audio file and no text")
            audio = make_tts(seg["text"], seg.get("voice", voice),
                             os.path.join(build_dir, f"{sid}.mp3"))

        cues = cues_for(audio, os.path.join(build_dir, sid))
        duration = cues[-1]["end"] if cues else 1.0
        duration = max(duration, seg.get("min_duration_sec", 0))

        cues_path = os.path.join(build_dir, f"{sid}.cues.json")
        with open(cues_path, "w") as f:
            json.dump(cues, f, indent=1)

        timeline["segments"].append({
            "id": sid,
            "audio": os.path.abspath(audio),
            "cues": os.path.abspath(cues_path),
            "start_sec": round(start_sec, 3),
            "duration_sec": round(duration, 3),
            "expression": seg.get("expression", "neutral"),
            "actions": seg.get("actions", []),
        })
        start_sec += duration + seg.get("pause_after_sec", 0.4)

    with open(os.path.join(build_dir, "timeline.json"), "w") as f:
        json.dump(timeline, f, indent=2)
    print(f"Wrote {len(timeline['segments'])} segments, total {start_sec:.1f}s")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 prepare_audio.py <lesson.json>")
    main(sys.argv[1])
