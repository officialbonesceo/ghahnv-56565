#!/usr/bin/env python3
"""Patch teach script: Tripo cartoon look first. NO bad shape-key warps (chest/forehead)."""
from pathlib import Path
import re

p = Path("scripts/mike_teach_topic.py")
t = p.read_text()
if len(t) < 5000:
    raise SystemExit(f"script too short {len(t)}")

# 1) Replace mouth shape key with NO-OP (keeps call site, never deforms mesh)
new_mouth = '''
def ensure_mouth_shape_key(body, arm=None):
    """DISABLED warping: painted smile stays clean (Tripo look first).
    Wrong height bands were moving chest/forehead and made mesh rubbery.
    """
    me = body.data
    if me.shape_keys is None:
        body.shape_key_add(name="Basis", from_mix=False)
    for kb in list(me.shape_keys.key_blocks):
        if kb.name.lower() in ("mouth_open", "mouth", "jaw_open"):
            try:
                body.shape_key_remove(key=kb)
            except Exception:
                pass
    # Zero-effect key so animate_mouth_from_audio still works without deforming
    kb = body.shape_key_add(name="mouth_open", from_mix=False)
    kb.value = 0.0
    print("SHAPEKEY_MOUTH_DISABLED clean Tripo face (no warp)")
    return kb
'''

m = re.search(r"\ndef ensure_mouth_shape_key\(.*?
\ndef sequence_body", t, re.S)
if not m:
    raise SystemExit("could not find ensure_mouth_shape_key")
t = t[: m.start()] + "\n" + new_mouth.strip() + "\n\ndef sequence_body" + t[m.end() :]

t = t.replace(
    "kb = ensure_mouth_shape_key(body)",
    "kb = ensure_mouth_shape_key(body, arm)",
)

t = t.replace("walk_end = int(fps * 4)", "walk_end = 1")
t = t.replace("walk_end = int(fps * 3)", "walk_end = 1")
t = t.replace("walk_end = int(fps * 2)", "walk_end = 1")

if 'add_strip(walk or explain, 1, walk_end, "walk")' in t:
    t = t.replace(
        'add_strip(walk or explain, 1, walk_end, "walk")\n    add_strip(explain or walk, walk_end + 1, total, "explain")',
        'add_strip(explain or walk, 1, total, "explain")\n    print("BODY explain-only (no walk rubber)")',
    )

for a, b in [
    ('mat_simple("Back", (0.16, 0.16, 0.17))', 'mat_simple("Back", (0.08, 0.08, 0.09))'),
    ('mat_simple("Back", (0.24, 0.24, 0.26))', 'mat_simple("Back", (0.08, 0.08, 0.09))'),
    ('mat_simple("Back", (0.12, 0.12, 0.13))', 'mat_simple("Back", (0.08, 0.08, 0.09))'),
    ('mat_simple("Back", (0.10, 0.10, 0.11))', 'mat_simple("Back", (0.08, 0.08, 0.09))'),
    ('mat_simple("Floor", (0.12, 0.12, 0.13))', 'mat_simple("Floor", (0.05, 0.05, 0.06))'),
    ('mat_simple("Floor", (0.20, 0.20, 0.21))', 'mat_simple("Floor", (0.05, 0.05, 0.06))'),
    ('mat_simple("Floor", (0.18, 0.18, 0.19))', 'mat_simple("Floor", (0.05, 0.05, 0.06))'),
    ('mat_simple("Floor", (0.07, 0.07, 0.08))', 'mat_simple("Floor", (0.05, 0.05, 0.06))'),
    ("world.color = (0.11, 0.11, 0.12)", "world.color = (0.05, 0.05, 0.06)"),
    ("world.color = (0.30, 0.30, 0.32)", "world.color = (0.05, 0.05, 0.06)"),
    ("world.color = (0.28, 0.28, 0.30)", "world.color = (0.05, 0.05, 0.06)"),
    ("world.color = (0.08, 0.08, 0.09)", "world.color = (0.05, 0.05, 0.06)"),
    ("world.color = (0.06, 0.06, 0.07)", "world.color = (0.05, 0.05, 0.06)"),
]:
    if a in t:
        t = t.replace(a, b, 1)
        print("BG", a[:35])

if 'scene.display.shading.light = "STUDIO"' in t:
    t = t.replace('scene.display.shading.light = "STUDIO"', 'scene.display.shading.light = "FLAT"', 1)
    print("WB FLAT")
if "show_specular_highlight = True" in t:
    t = t.replace("show_specular_highlight = True", "show_specular_highlight = False", 1)

if 'view_transform = "Standard"' in t and "exposure" not in t[t.find("view_transform"):t.find("view_transform")+200]:
    t = t.replace(
        'scene.view_settings.view_transform = "Standard"',
        'scene.view_settings.view_transform = "Standard"\n        scene.view_settings.exposure = 0.25',
        1,
    )
    print("EXPOSURE")

t = t.replace(
    "Vector((0.12, -1.30, head.z)), head, 50)",
    "Vector((0.0, -3.2, mid.z + 0.05)), mid, 42)",
)

if "use_deform_preserve_volume" not in t:
    t = t.replace(
        "ensure_textures_visible(body)",
        "ensure_textures_visible(body)\n    if body is not None:\n        for mod in body.modifiers:\n            if mod.type == \"ARMATURE\":\n                try:\n                    mod.use_deform_preserve_volume = True\n                except Exception:\n                    pass",
        1,
    )
    print("PRESERVE_VOLUME")

p.write_text(t)
print("OK", p.stat().st_size)
print("PATCH_OK tripo look, no mesh warp")
