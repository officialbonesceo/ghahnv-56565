#!/usr/bin/env python3
"""Patch: mouth on forehead -> lower face via Head bone; Tripo dark bg; less rubber."""
from pathlib import Path
import re

p = Path("scripts/mike_teach_topic.py")
t = p.read_text()
if len(t) < 5000:
    raise SystemExit(f"script too short {len(t)}")

new_mouth = '''
def ensure_mouth_shape_key(body, arm=None):
    """Lower-face only, relative to Head bone — never forehead."""
    me = body.data
    if me.shape_keys is None:
        body.shape_key_add(name="Basis", from_mix=False)
    for kb in list(me.shape_keys.key_blocks):
        if kb.name.lower() in ("mouth_open", "mouth", "jaw_open"):
            try:
                body.shape_key_remove(key=kb)
            except Exception:
                pass

    head_w = None
    if arm is not None:
        for nm in ("mixamorig:Head", "Head", "mixamorig:head", "head"):
            pb = arm.pose.bones.get(nm)
            if pb is not None:
                head_w = (arm.matrix_world @ pb.matrix) @ Vector((0, 0, 0))
                break

    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    mn = Vector((min(xs), min(ys), min(zs)))
    mx = Vector((max(xs), max(ys), max(zs)))
    size = mx - mn
    h = max(size.z, 1e-6)
    cx = (mn.x + mx.x) * 0.5

    head_local_z = None
    if head_w is not None and body is not None:
        try:
            inv = body.matrix_world.inverted()
            head_l = inv @ head_w
            head_local_z = head_l.z
            print("HEAD_LOCAL_Z", round(head_local_z, 4))
        except Exception as e:
            print("HEAD_XFORM", e)

    # Mouth band BELOW head center (chin / lips), not forehead
    if head_local_z is not None:
        mouth_z1 = head_local_z - h * 0.02
        mouth_z0 = head_local_z - h * 0.14
    else:
        mouth_z1 = mn.z + h * 0.88
        mouth_z0 = mn.z + h * 0.78

    if mouth_z0 > mouth_z1:
        mouth_z0, mouth_z1 = mouth_z1, mouth_z0

    mouth_x_half = size.x * 0.10
    lower_down = h * 0.018
    upper_up = h * 0.005
    fwd = h * 0.006

    kb = body.shape_key_add(name="mouth_open", from_mix=False)
    moved = 0
    for i, v in enumerate(me.vertices):
        if not (mouth_z0 <= v.co.z <= mouth_z1):
            continue
        dx = abs(v.co.x - cx)
        if dx > mouth_x_half:
            continue
        y_norm = (v.co.y - mn.y) / max(1e-6, size.y)
        if y_norm > 0.52:
            continue
        tz = (v.co.z - mouth_z0) / max(1e-6, mouth_z1 - mouth_z0)
        w = max(0.0, 1.0 - dx / mouth_x_half) ** 2
        if w < 0.08:
            continue
        if tz < 0.55:
            lip = w * max(0.0, 1.0 - abs(tz - 0.28) * 1.4)
            kb.data[i].co.z -= lower_down * lip
            kb.data[i].co.y -= fwd * lip * 0.5
            moved += 1
        else:
            lip = w * max(0.0, 1.0 - abs(tz - 0.72) * 2.2)
            if lip < 0.1:
                continue
            kb.data[i].co.z += upper_up * lip
            moved += 1

    print("SHAPEKEY_MOUTH_MOVED", moved, "band", round(mouth_z0, 4), round(mouth_z1, 4))
    if moved < 12:
        print("MOUTH_WEAK — subtle fallback below mid-head")
        mid_face = (mn.z + mx.z) * 0.5 + h * 0.25
        for i, v in enumerate(me.vertices):
            if v.co.z < mid_face or v.co.z > mn.z + h * 0.92:
                continue
            if abs(v.co.x - cx) > size.x * 0.12:
                continue
            kb.data[i].co.z -= lower_down * 0.5
            moved += 1
        print("SHAPEKEY_FALLBACK", moved)
    kb.value = 0.0
    return kb
'''

m = re.search(r"\ndef ensure_mouth_shape_key\(body.*?\n\ndef sequence_body", t, re.S)
if not m:
    raise SystemExit("could not find ensure_mouth_shape_key")

t = t[: m.start()] + "\n" + new_mouth.strip() + "\n\ndef sequence_body" + t[m.end() :]

t = t.replace(
    "kb = ensure_mouth_shape_key(body)",
    "kb = ensure_mouth_shape_key(body, arm)",
)

for a, b in [
    ("v = min(1.0, (v - 0.08) / 0.75) ** 0.7", "v = min(0.55, (v - 0.12) / 0.65) ** 0.8"),
    ("v = min(0.75, (v - 0.10) / 0.70) ** 0.75", "v = min(0.55, (v - 0.12) / 0.65) ** 0.8"),
    ("if v < 0.08:", "if v < 0.12:"),
    ("if v < 0.10:", "if v < 0.12:"),
]:
    if a in t:
        t = t.replace(a, b, 1)
        print("ENV", a[:30])

for a, b in [
    ('mat_simple("Back", (0.16, 0.16, 0.17))', 'mat_simple("Back", (0.10, 0.10, 0.11))'),
    ('mat_simple("Back", (0.24, 0.24, 0.26))', 'mat_simple("Back", (0.10, 0.10, 0.11))'),
    ('mat_simple("Floor", (0.12, 0.12, 0.13))', 'mat_simple("Floor", (0.07, 0.07, 0.08))'),
    ('mat_simple("Floor", (0.20, 0.20, 0.21))', 'mat_simple("Floor", (0.07, 0.07, 0.08))'),
    ("world.color = (0.11, 0.11, 0.12)", "world.color = (0.06, 0.06, 0.07)"),
    ("world.color = (0.30, 0.30, 0.32)", "world.color = (0.06, 0.06, 0.07)"),
    ("walk_end = int(fps * 4)", "walk_end = int(fps * 2)"),
    ("walk_end = int(fps * 3)", "walk_end = int(fps * 2)"),
]:
    if a in t:
        t = t.replace(a, b, 1)
        print("LIT", a[:40])

p.write_text(t)
print("OK", p.stat().st_size)
assert "ensure_mouth_shape_key(body, arm)" in t
assert "head_local_z" in t
print("PATCH_OK")
