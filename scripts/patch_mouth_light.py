#!/usr/bin/env python3
"""Patch mike_teach_topic.py for softer mouth + brighter lighting."""
from pathlib import Path

p = Path("scripts/mike_teach_topic.py")
t = p.read_text()
if len(t) < 5000:
    raise SystemExit(f"script too short ({len(t)}) — assemble first")

# --- Soften mouth displacements in ensure_mouth_shape_key ---
replacements = [
    ("mouth_x_half = size.x * 0.18", "mouth_x_half = size.x * 0.12"),
    ("lower_down = h * 0.055", "lower_down = h * 0.028"),
    ("upper_up = h * 0.014", "upper_up = h * 0.008"),
    ("fwd = h * 0.018", "fwd = h * 0.010"),
    ("mouth_z0 = mn.z + h * 0.64", "mouth_z0 = mn.z + h * 0.78"),
    ("mouth_z1 = mn.z + h * 0.76", "mouth_z1 = mn.z + h * 0.86"),
    # Cap lip-sync open amount (was up to 1.0)
    ("v = min(1.0, (v - 0.08) / 0.75) ** 0.7", "v = min(0.75, (v - 0.10) / 0.70) ** 0.75"),
    ("if v < 0.08:", "if v < 0.10:"),
]

# Brighter world + lights
replacements += [
    ('mat_simple("Back", (0.16, 0.16, 0.17))', 'mat_simple("Back", (0.24, 0.24, 0.26))'),
    ('mat_simple("Floor", (0.12, 0.12, 0.13))', 'mat_simple("Floor", (0.20, 0.20, 0.21))'),
    ("world.color = (0.11, 0.11, 0.12)", "world.color = (0.30, 0.30, 0.32)"),
    ("((2.2, -2.6, 3.2), 360, 4.5)", "((1.8, -3.0, 3.5), 450, 6.0)"),
    ("((-2.2, -2.0, 2.5), 200, 4.0)", "((-2.0, -2.5, 2.8), 300, 5.5)"),
    ("((0, 0.3, 4.2), 140, 5.5)", "((0.0, -1.0, 4.5), 220, 7.0)"),
    ("sun.data.energy = 2.0", "sun.data.energy = 1.4"),
]

n = 0
for a, b in replacements:
    if a in t:
        t = t.replace(a, b, 1)
        n += 1
        print("PATCH", a[:40], "->", b[:40])
    else:
        print("SKIP", a[:50])

p.write_text(t)
print("PATCHED", n, "size", p.stat().st_size)
