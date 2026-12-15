"""Procedural Mike body (NO animation clips).

Gestures (Mixamo pose bones, Euler XYZ local):
  explain_sway — palms center then open L/R in unison (teaching talk)
  point_right  — right arm aims at prop/board on the right
  point_left   — left arm aims at prop/board on the left
  pray_center  — hands toward chest center

Layout:
  prop/board on right → Mike root shifts left + point_right
  prop/board on left  → Mike root shifts right + point_left
  clear stage         → Mike center + explain_sway
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Euler, Vector


def _pb(arm, *names):
    for n in names:
        b = arm.pose.bones.get(n)
        if b is not None:
            return b
    return None


def _set_euler(pb, xyz, frame):
    if pb is None:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler((xyz[0], xyz[1], xyz[2]), "XYZ")
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def _clear_nla(arm):
    if arm is None:
        return
    if not arm.animation_data:
        arm.animation_data_create()
    while arm.animation_data.nla_tracks:
        arm.animation_data.nla_tracks.remove(arm.animation_data.nla_tracks[0])
    arm.animation_data.action = None


def spawn_mono_prop(side="right", kind="sphere"):
    """Grey mono prop on left or right of stage."""
    x = 0.95 if side == "right" else -0.95
    if kind == "board":
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 1.2, 1.45))
        obj = bpy.context.active_object
        obj.name = "MonoPropBoard"
        obj.scale = (0.55, 0.04, 0.4)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(x, 1.0, 1.35))
        obj = bpy.context.active_object
        obj.name = "MonoProp"
    mat = bpy.data.materials.new(name="MonoPropMat")
    try:
        mat.use_nodes = False
    except Exception:
        pass
    mat.diffuse_color = (0.75, 0.75, 0.78, 1.0)
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    # hide before prop_in frame via scale keyframes optional — visible always for v1
    print("PROP", side, obj.name)
    return obj, Vector((x, 1.0, 1.35))


def sequence_procedural(arm, root, fps, total, prop_side="right"):
    """Keyframe procedural body. No clips."""
    if arm is None:
        print("NO_ARM")
        return
    _clear_nla(arm)

    r_arm = _pb(arm, "mixamorig:RightArm", "RightArm")
    r_fore = _pb(arm, "mixamorig:RightForeArm", "RightForeArm")
    l_arm = _pb(arm, "mixamorig:LeftArm", "LeftArm")
    l_fore = _pb(arm, "mixamorig:LeftForeArm", "LeftForeArm")

    # Timeline (seconds)
    # 0–2.5  center, pray → explain sway
    # 2.5–8  explain sway (talk)
    # 8–9    prop appears → aside
    # 9–16   point at prop
    # 16–end explain sway center again
    f = fps
    t_sway0, t_sway1 = int(f * 0.5), int(f * 8.0)
    t_aside = int(f * 8.5)
    t_point0, t_point1 = int(f * 9.0), int(f * 16.0)
    t_back = int(f * 17.0)

    # Rest / pray (arms toward center-front)
    pray_r = (0.55, -0.15, 0.85)
    pray_l = (0.55, 0.15, -0.85)
    pray_rf = (0.9, 0.0, 0.1)
    pray_lf = (0.9, 0.0, -0.1)

    # Open explain (arms out L/R)
    open_r = (0.25, 0.05, 1.15)
    open_l = (0.25, -0.05, -1.15)
    open_rf = (0.45, 0.0, 0.0)
    open_lf = (0.45, 0.0, 0.0)

    # Point right / left
    point_r_arm = (0.35, -0.2, 1.45)
    point_r_fore = (0.55, 0.0, 0.15)
    point_l_idle = (0.2, 0.0, -0.35)
    point_l_arm = (0.35, 0.2, -1.45)
    point_l_fore = (0.55, 0.0, -0.15)
    point_r_idle = (0.2, 0.0, 0.35)

    def key_pose(frame, r, rf, l, lf):
        _set_euler(r_arm, r, frame)
        _set_euler(r_fore, rf, frame)
        _set_euler(l_arm, l, frame)
        _set_euler(l_fore, lf, frame)

    # start pray
    key_pose(1, pray_r, pray_rf, pray_l, pray_lf)
    # open
    key_pose(t_sway0, open_r, open_rf, open_l, open_lf)

    # explain sway: oscillate open width a few times
    for i, t in enumerate([2.0, 3.5, 5.0, 6.5, 8.0]):
        fr = int(f * t)
        if i % 2 == 0:
            key_pose(fr, open_r, open_rf, open_l, open_lf)
        else:
            # slightly more open
            key_pose(
                fr,
                (0.2, 0.08, 1.35),
                open_rf,
                (0.2, -0.08, -1.35),
                open_lf,
            )

    # aside + point
    if root is not None:
        root.keyframe_insert(data_path="location", frame=t_sway1)
        if prop_side == "right":
            root.location.x = -0.45
        else:
            root.location.x = 0.45
        root.keyframe_insert(data_path="location", frame=t_aside)

    if prop_side == "right":
        key_pose(t_point0, point_r_arm, point_r_fore, point_l_idle, (0.2, 0, 0))
        key_pose(t_point1, point_r_arm, point_r_fore, point_l_idle, (0.2, 0, 0))
    else:
        key_pose(t_point0, point_r_idle, (0.2, 0, 0), point_l_arm, point_l_fore)
        key_pose(t_point1, point_r_idle, (0.2, 0, 0), point_l_arm, point_l_fore)

    # return center explain
    if root is not None:
        root.location.x = 0.0
        root.keyframe_insert(data_path="location", frame=t_back)
    key_pose(t_back, open_r, open_rf, open_l, open_lf)
    key_pose(total, open_r, open_rf, open_l, open_lf)

    # smooth interpolation
    if arm.animation_data and arm.animation_data.action:
        for fc in arm.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
    print("PROCEDURAL_BODY", prop_side, "frames", total)


def run_procedural_body(arm, root, fps, total):
    """Entry used by teach inject. Reads director prop side if present."""
    side = "right"
    try:
        import json

        p = Path("data/director.json")
        if p.exists():
            d = json.loads(p.read_text())
            props = d.get("props") or []
            # alternate by title hash-ish
            title = d.get("title") or ""
            side = "left" if (len(title) % 2 == 1) else "right"
            if props:
                print("DIR_PROPS", props)
    except Exception as e:
        print("DIR_SIDE", e)
    spawn_mono_prop(side=side, kind="sphere")
    sequence_procedural(arm, root, fps, total, prop_side=side)
