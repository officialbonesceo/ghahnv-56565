#!/usr/bin/env python3
"""Mike content director — chooses non-templated beats from topic/script.

Writes data/director.json used by 3D teach + overlay step.
Tags the engine understands:
  HOOK: question | myth | notice | exam
  CAM: full | face_slam | board | medium | side
  STAMP: EXAM TIP | MYTH | FACT | REMEMBER | STEP
  THINK: short phrase for thought bubble
"""
from __future__ import annotations

import json
import re
from pathlib import Path


def _pick_hook(title: str, extract: str) -> str:
    t = (title + " " + extract).lower()
    if any(w in t for w in ("myth", "wrong", "not true", "misconception")):
        return "myth"
    if any(w in t for w in ("exam", "jamb", "waec", "test", "marks")):
        return "exam"
    if "?" in extract[:120]:
        return "question"
    return "notice"


def _pick_stamp(title: str, extract: str) -> str:
    t = (title + " " + extract).lower()
    if any(w in t for w in ("myth", "wrong", "not true")):
        return "MYTH"
    if any(w in t for w in ("process", "steps", "cycle", "stages")):
        return "STEP"
    if any(w in t for w in ("exam", "remember", "key", "marks")):
        return "EXAM TIP"
    return "REMEMBER"


def _think_phrase(title: str, extract: str) -> str:
    first = extract.split(".")[0].strip() if extract else title
    # keep bubble short
    words = first.split()
    if len(words) > 8:
        first = " ".join(words[:8]) + "…"
    return first[:56] if first else title[:40]


def _board_lines(title: str, extract: str) -> list[str]:
    sents = [s.strip() for s in re.split(r"[.!?]\s+", extract) if s.strip()]
    lines = [title.strip() or "Lesson"]
    for s in sents[:3]:
        if s.lower() != lines[0].lower():
            lines.append(s[:48])
    if len(lines) < 2:
        lines.append("Key idea")
    return lines[:4]


def build_director(topic: dict, script: str = "") -> dict:
    title = (topic.get("title") or "Lesson").strip()
    extract = (topic.get("extract") or "").strip()
    hook = _pick_hook(title, extract)
    stamp = _pick_stamp(title, extract)
    think = _think_phrase(title, extract)
    board = _board_lines(title, extract)

    # Timeline in seconds (engine maps to frames via fps)
    # Board-priority window: teach middle — board large, character edge still visible
    plan = {
        "version": 1,
        "title": title,
        "hook": hook,
        "stamp": stamp,
        "think": think,
        "board_lines": board,
        "camera": [
            {"t": 0.0, "mode": "full", "note": "room + full body"},
            {"t": 0.8, "mode": "face_slam", "note": "hook slam to face"},
            {"t": 2.4, "mode": "medium", "note": "pull back teach"},
            {"t": 5.5, "mode": "board", "note": "board priority, hand in frame"},
            {"t": 11.0, "mode": "side", "note": "side energy"},
            {"t": 16.0, "mode": "face_soft", "note": "soft close for stamp"},
            {"t": 22.0, "mode": "medium", "note": "end hold"},
        ],
        "overlays": [
            {"t": 1.0, "dur": 2.2, "type": "think", "text": think},
            {"t": 15.5, "dur": 3.5, "type": "stamp", "text": stamp},
        ],
        "script_preview": (script or "")[:200],
    }
    return plan


def main():
    topic_path = Path("topic.json")
    script_path = Path("script.txt")
    out = Path("data/director.json")
    topic = {}
    if topic_path.exists():
        topic = json.loads(topic_path.read_text())
    script = script_path.read_text() if script_path.exists() else ""
    plan = build_director(topic, script)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=2))
    # also board lines for classroom
    bl = Path("assets/blender/board_lines.txt")
    bl.parent.mkdir(parents=True, exist_ok=True)
    bl.write_text("\n".join(plan["board_lines"]) + "\n")
    print("DIRECTOR", plan["hook"], plan["stamp"], plan["think"][:40])
    print("BOARD", plan["board_lines"])


if __name__ == "__main__":
    main()
