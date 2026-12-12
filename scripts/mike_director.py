#!/usr/bin/env python3
"""Mike content director v2 — non-templated production choices.

Writes data/director.json for 3D + overlay + future 2D wire-up.

ANIM (production only — no Alert):
  walk | tripo_teach | agree

CAM modes:
  full | face_slam | medium | board | side | face_soft | push_in | pull_back

SFX tags (Lane-style, Mike-appropriate):
  whoosh | slam | soft_pop | none

CAPTION safe zone (9:16 TikTok/YouTube Shorts):
  Avoid top-left profile, bottom-right like/share, bottom description strip.
  Preferred: center-mid capsule, y ~ 38–48% of height.

PROPS: keyword → Lucide / Tabler / Material icon names (free commercial).
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

# ---- production animation pool (AI picks order; Alert banned) ----
ANIM_POOL = ("walk", "tripo_teach", "agree")

# ---- camera library ----
CAM_LIBRARY = {
    "full": {"note": "room + full body establish", "sfx": "none"},
    "face_slam": {"note": "hard zoom to face for hook", "sfx": "whoosh_slam"},
    "medium": {"note": "waist-up teach", "sfx": "soft_pop"},
    "board": {"note": "board priority, hand edge visible", "sfx": "whoosh"},
    "side": {"note": "side energy angle", "sfx": "whoosh"},
    "face_soft": {"note": "soft close for stamp/recap", "sfx": "soft_pop"},
    "push_in": {"note": "slow push into character", "sfx": "whoosh"},
    "pull_back": {"note": "pull to show board + body", "sfx": "whoosh"},
}

# TikTok / YT Shorts UI avoid zones (fractions of 720x1280)
CAPTION_SAFE = {
    "style": "capsule",
    "font_weight": "bold",
    "max_words": 6,
    "max_chars": 32,
    "fontsize_ratio": 0.038,  # ~48px at 1280
    "box": True,
    "box_opacity": 0.72,
    # preferred band — center-mid, clear of profile / like / desc
    "x_align": "center",
    "y_min": 0.36,
    "y_max": 0.50,
    "y_default": 0.42,
    "avoid": {
        "top_left_profile": {"x": [0.0, 0.28], "y": [0.0, 0.14]},
        "top_right_menu": {"x": [0.78, 1.0], "y": [0.0, 0.12]},
        "right_actions": {"x": [0.82, 1.0], "y": [0.35, 0.78]},  # like share comment
        "bottom_desc": {"x": [0.0, 1.0], "y": [0.82, 1.0]},
        "bottom_captions_ui": {"x": [0.0, 1.0], "y": [0.72, 0.88]},
    },
}

# Free commercial icon sources for props (no Flaticon credit trap)
PROP_SOURCES = {
    "primary": "https://lucide.dev",  # ISC
    "also": [
        "https://tabler.io/icons",  # MIT
        "https://fonts.google.com/icons",  # Material Symbols Apache 2.0
        "https://css.gg",  # MIT (css icons)
    ],
    "avoid_free_tier_credit": ["flaticon", "icons8 free", "noun project free"],
}

# topic keyword → lucide-style icon names for optional stamp/bubble props
PROP_MAP = {
    "water": ["droplets", "waves"],
    "cycle": ["refresh-cw", "repeat"],
    "sun": ["sun"],
    "plant": ["leaf", "sprout"],
    "photo": ["sun", "leaf"],
    "oxygen": ["wind"],
    "exam": ["clipboard-check", "graduation-cap"],
    "math": ["calculator", "sigma"],
    "code": ["code-2", "terminal"],
    "money": ["coins", "wallet"],
    "heart": ["heart-pulse"],
    "brain": ["brain"],
    "earth": ["globe-2"],
    "default": ["lightbulb", "book-open"],
}


def _stable_pick(seed: str, options: list[str]) -> str:
    h = int(hashlib.md5(seed.encode()).hexdigest()[:8], 16)
    return options[h % len(options)]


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
    if any(w in t for w in ("fact", "true", "actually")):
        return "FACT"
    return "REMEMBER"


def _think_phrase(title: str, extract: str) -> str:
    first = extract.split(".")[0].strip() if extract else title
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


def _pick_anims(title: str, extract: str, hook: str) -> list[dict]:
    """Choose ordered body clips from production pool — varies per topic."""
    seed = title + "|" + extract[:80]
    # Always start with short walk, never Alert
    seq = ["walk"]
    mid_a = _stable_pick(seed + "m1", ["tripo_teach", "agree"])
    mid_b = "agree" if mid_a == "tripo_teach" else "tripo_teach"
    if hook in ("exam", "myth"):
        # more agreement / emphasis
        seq += [mid_b, "agree", mid_a, "agree"]
    else:
        seq += [mid_a, "agree", mid_b, "agree"]
    # timeline slots (seconds)
    slots = [0.0, 0.6, 4.0, 10.0, 18.0]
    out = []
    for i, name in enumerate(seq):
        t0 = slots[i] if i < len(slots) else 18.0 + i
        t1 = slots[i + 1] if i + 1 < len(slots) else 40.0
        out.append({"t": t0, "t_end": t1, "anim": name, "pool": list(ANIM_POOL)})
    return out


def _pick_camera(hook: str, title: str) -> list[dict]:
    """Vary camera path; always include face_slam on hook + board window."""
    seed = hook + "|" + title
    side_or_push = _stable_pick(seed + "c1", ["side", "push_in"])
    end_mode = _stable_pick(seed + "c2", ["medium", "face_soft", "pull_back"])
    cams = [
        {"t": 0.0, "mode": "full", **CAM_LIBRARY["full"]},
        {"t": 0.7, "mode": "face_slam", **CAM_LIBRARY["face_slam"]},
        {"t": 2.2, "mode": "pull_back", **CAM_LIBRARY["pull_back"]},
        {"t": 3.8, "mode": "medium", **CAM_LIBRARY["medium"]},
        {"t": 5.5, "mode": "board", **CAM_LIBRARY["board"]},
        {"t": 9.5, "mode": "board", **CAM_LIBRARY["board"]},
        {"t": 12.0, "mode": side_or_push, **CAM_LIBRARY[side_or_push]},
        {"t": 16.0, "mode": "face_soft", **CAM_LIBRARY["face_soft"]},
        {"t": 20.0, "mode": end_mode, **CAM_LIBRARY[end_mode]},
        {"t": 26.0, "mode": "medium", **CAM_LIBRARY["medium"]},
    ]
    return cams


def _sfx_events(camera: list[dict], overlays: list[dict]) -> list[dict]:
    """Whoosh/slam beats aligned to camera cuts and stamps (Lane pattern)."""
    events = []
    for c in camera:
        sfx = c.get("sfx") or "none"
        t = float(c.get("t") or 0)
        if sfx == "whoosh_slam":
            events.append({"t": max(0.0, t - 0.08), "kind": "whoosh", "gain": 0.55})
            events.append({"t": t, "kind": "slam", "gain": 0.85})
        elif sfx == "whoosh":
            events.append({"t": max(0.0, t - 0.05), "kind": "whoosh", "gain": 0.4})
        elif sfx == "soft_pop":
            events.append({"t": t, "kind": "soft_pop", "gain": 0.35})
    for ov in overlays:
        if ov.get("type") == "stamp":
            t = float(ov.get("t") or 0)
            events.append({"t": max(0.0, t - 0.06), "kind": "whoosh", "gain": 0.45})
            events.append({"t": t, "kind": "slam", "gain": 0.9})
    events.sort(key=lambda e: e["t"])
    return events


def _caption_chunks(script: str, title: str) -> list[dict]:
    """Short on-screen captions in safe mid band — max ~6 words."""
    text = (script or title or "").strip()
    # split into short phrases
    parts = re.split(r"[.!?]+\s*", text)
    chunks = []
    t = 0.8
    for p in parts:
        p = re.sub(r"\s+", " ", p).strip()
        if len(p) < 4:
            continue
        words = p.split()
        # break into <= 6 words
        for i in range(0, len(words), 6):
            bit = " ".join(words[i : i + 6])
            if len(bit) > 32:
                bit = bit[:29] + "…"
            chunks.append({
                "t": round(t, 2),
                "dur": 2.4,
                "text": bit,
                "y": CAPTION_SAFE["y_default"],
                "style": CAPTION_SAFE["style"],
            })
            t += 2.6
            if len(chunks) >= 8:
                return chunks
    if not chunks:
        chunks.append({
            "t": 1.0, "dur": 3.0, "text": (title or "Lesson")[:32],
            "y": CAPTION_SAFE["y_default"], "style": "capsule",
        })
    return chunks


def _pick_props(title: str, extract: str) -> list[str]:
    t = (title + " " + extract).lower()
    found = []
    for key, icons in PROP_MAP.items():
        if key == "default":
            continue
        if key in t:
            found.extend(icons)
    if not found:
        found = list(PROP_MAP["default"])
    # unique preserve order
    out = []
    for x in found:
        if x not in out:
            out.append(x)
    return out[:3]


def build_director(topic: dict, script: str = "") -> dict:
    title = (topic.get("title") or "Lesson").strip()
    extract = (topic.get("extract") or "").strip()
    hook = _pick_hook(title, extract)
    stamp = _pick_stamp(title, extract)
    think = _think_phrase(title, extract)
    board = _board_lines(title, extract)
    anims = _pick_anims(title, extract, hook)
    camera = _pick_camera(hook, title)
    overlays = [
        {"t": 1.0, "dur": 2.2, "type": "think", "text": think},
        {"t": 15.5, "dur": 3.5, "type": "stamp", "text": stamp},
    ]
    captions = _caption_chunks(script or extract, title)
    sfx = _sfx_events(camera, overlays)
    props = _pick_props(title, extract)

    plan = {
        "version": 2,
        "title": title,
        "hook": hook,
        "stamp": stamp,
        "think": think,
        "board_lines": board,
        "animations": anims,
        "animation_pool": list(ANIM_POOL),
        "camera": camera,
        "sfx": sfx,
        "overlays": overlays,
        "captions": captions,
        "caption_safe": CAPTION_SAFE,
        "props": props,
        "prop_sources": PROP_SOURCES,
        "voice": {
            "style": "cartoon_clear",
            "edge_voice": "en-US-GuyNeural",
            "rate": "+35%",
            "pitch": "+12Hz",
            "note": "faster cartoon but still human-understandable",
        },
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
    bl = Path("assets/blender/board_lines.txt")
    bl.parent.mkdir(parents=True, exist_ok=True)
    bl.write_text("\n".join(plan["board_lines"]) + "\n")
    print("DIRECTOR_V2", plan["hook"], plan["stamp"])
    print("ANIMS", [a["anim"] for a in plan["animations"]])
    print("CAM", [c["mode"] for c in plan["camera"]])
    print("SFX", len(plan["sfx"]), "events")
    print("CAPS", len(plan["captions"]), "safe_y", plan["caption_safe"]["y_default"])
    print("PROPS", plan["props"])


if __name__ == "__main__":
    main()
