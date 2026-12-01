"""Reusable Mike teach gesture library.
Poses: rest, open, point_left/right/up/down, raise_45/90 L/R/both,
       hand_hip, think_jaw, wave, shrug.
"""
from __future__ import annotations
import math
import bpy
from mathutils import Euler

ARM_L = ("mixamorig:LeftArm", "LeftArm")
ARM_R = ("mixamorig:RightArm", "RightArm")
FORE_L = ("mixamorig:LeftForeArm", "LeftForeArm")
FORE_R = ("mixamorig:RightForeArm", "RightForeArm")

def _bone(arm, names):
    for n in names:
        pb = arm.pose.bones.get(n)
        if pb is not None:
            return pb
    return None

def _kf(pb, frame, xyz):
    if pb is None:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler(xyz, "XYZ")
    pb.keyframe_insert(data_path="rotation_euler", frame=int(frame))

def _r(*deg):
    return tuple(math.radians(d) for d in deg)

POSES = {
    "rest": (_r(0, 0, 0), _r(0, 0, 0), _r(0, 0, 0), _r(0, 0, 0)),
    "open": (_r(-10, 0, 35), _r(-10, 0, -35), _r(-15, 0, 0), _r(-15, 0, 0)),
    "point_right": (_r(0, 0, 10), _r(-40, 5, -50), _r(0, 0, 0), _r(-35, 0, 0)),
    "point_left": (_r(-40, -5, 50), _r(0, 0, -10), _r(-35, 0, 0), _r(0, 0, 0)),
    "point_up": (_r(0, 0, 15), _r(-20, 0, -25), _r(0, 0, 0), _r(-70, 0, 0)),
    "point_down": (_r(0, 0, 10), _r(25, 0, -30), _r(0, 0, 0), _r(20, 0, 0)),
    "raise_45_r": (_r(0, 0, 5), _r(-15, 0, -45), _r(0, 0, 0), _r(-20, 0, 0)),
    "raise_45_l": (_r(-15, 0, 45), _r(0, 0, -5), _r(-20, 0, 0), _r(0, 0, 0)),
    "raise_90_r": (_r(0, 0, 5), _r(-10, 0, -80), _r(0, 0, 0), _r(-25, 0, 0)),
    "raise_90_l": (_r(-10, 0, 80), _r(0, 0, -5), _r(-25, 0, 0), _r(0, 0, 0)),
    "raise_both": (_r(-10, 0, 75), _r(-10, 0, -75), _r(-15, 0, 0), _r(-15, 0, 0)),
    "hand_hip": (_r(40, 10, 25), _r(-10, 0, -20), _r(50, 0, 0), _r(-10, 0, 0)),
    "think_jaw": (_r(0, 0, 15), _r(-55, 20, -15), _r(0, 0, 0), _r(-70, 30, 0)),
    "wave_r": (_r(0, 0, 5), _r(-20, 0, -70), _r(0, 0, 0), _r(-40, 0, 25)),
    "shrug": (_r(-25, 0, 50), _r(-25, 0, -50), _r(-30, 0, 0), _r(-30, 0, 0)),
}

def apply_pose(arm, pose_name, frame):
    pose = POSES.get(pose_name, POSES["rest"])
    la, ra, fl, fr = pose
    _kf(_bone(arm, ARM_L), frame, la)
    _kf(_bone(arm, ARM_R), frame, ra)
    _kf(_bone(arm, FORE_L), frame, fl)
    _kf(_bone(arm, FORE_R), frame, fr)

def animate_teach_hands(arm, fps, total):
    if arm is None:
        print("HANDS no arm")
        return
    if not arm.animation_data:
        arm.animation_data_create()
    beats = [
        (0.3, "rest"), (1.5, "wave_r"), (3.0, "open"), (5.5, "rest"),
        (7.5, "point_right"), (10.0, "rest"), (12.0, "raise_45_r"), (14.5, "open"),
        (17.0, "think_jaw"), (19.5, "rest"), (21.5, "point_up"), (24.0, "raise_both"),
        (26.5, "rest"), (28.5, "hand_hip"), (31.0, "point_left"), (33.5, "shrug"),
        (36.0, "open"), (38.5, "rest"),
    ]
    for sec, name in beats:
        f = max(1, int(sec * fps))
        if f > total:
            break
        apply_pose(arm, name, f)
        print("HAND", name, "f", f)
    apply_pose(arm, "rest", total)
    try:
        arm["mike_gesture_lib"] = ",".join(POSES.keys())
        arm["mike_teach_hands"] = "Mike_TeachHands"
    except Exception:
        pass
    print("HANDS library poses", len(POSES), "beats", len(beats))
