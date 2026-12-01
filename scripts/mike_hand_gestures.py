"""Reusable Mike teach gesture library + script-timed me/you beats."""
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
    "open": (_r(-10, 0, 32), _r(-10, 0, -32), _r(-12, 0, 0), _r(-12, 0, 0)),
    "wave_r": (_r(0, 0, 5), _r(-15, 0, -70), _r(0, 0, 0), _r(-35, 0, 20)),
    "point_self": (_r(0, 0, 8), _r(-55, 18, -22), _r(0, 0, 0), _r(-48, 25, 0)),
    "chest_beat": (_r(0, 0, 8), _r(-62, 12, -18), _r(0, 0, 0), _r(-55, 18, 0)),
    "point_you": (_r(0, 0, 8), _r(-58, 5, -12), _r(0, 0, 0), _r(-42, 0, 0)),
    "point_right": (_r(0, 0, 8), _r(-38, 8, -55), _r(0, 0, 0), _r(-32, 0, 0)),
    "point_left": (_r(-38, -8, 55), _r(0, 0, -8), _r(-32, 0, 0), _r(0, 0, 0)),
    "point_up": (_r(0, 0, 10), _r(-18, 0, -28), _r(0, 0, 0), _r(-75, 0, 0)),
    "point_board": (_r(0, 0, 5), _r(-30, -10, -40), _r(0, 0, 0), _r(-25, -5, 0)),
    "raise_45_r": (_r(0, 0, 5), _r(-12, 0, -48), _r(0, 0, 0), _r(-18, 0, 0)),
    "raise_both": (_r(-8, 0, 72), _r(-8, 0, -72), _r(-12, 0, 0), _r(-12, 0, 0)),
    "hand_hip": (_r(42, 12, 28), _r(-8, 0, -18), _r(48, 0, 0), _r(-8, 0, 0)),
    "think_jaw": (_r(0, 0, 12), _r(-52, 22, -12), _r(0, 0, 0), _r(-68, 28, 0)),
    "shrug": (_r(-22, 0, 48), _r(-22, 0, -48), _r(-28, 0, 0), _r(-28, 0, 0)),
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
        (0.2, "rest"), (1.0, "wave_r"), (2.2, "point_self"), (3.0, "chest_beat"),
        (3.6, "open"), (5.0, "rest"), (6.5, "point_board"), (8.0, "open"),
        (9.5, "point_you"), (11.0, "open"), (12.5, "point_you"), (14.0, "think_jaw"),
        (15.5, "point_you"), (17.0, "open"), (18.5, "point_board"), (20.0, "raise_45_r"),
        (21.5, "open"), (23.0, "point_self"), (24.5, "rest"), (26.0, "point_you"),
        (27.5, "chest_beat"), (28.5, "point_you"), (30.0, "open"), (31.5, "wave_r"),
        (32.5, "rest"),
    ]
    for sec, name in beats:
        f = max(1, int(sec * fps))
        if f > total:
            break
        apply_pose(arm, name, f)
        if name == "chest_beat" and f + 4 <= total:
            apply_pose(arm, "point_self", f + 4)
            apply_pose(arm, "chest_beat", f + 8)
        print("HAND", name, "f", f)
    apply_pose(arm, "rest", total)
    try:
        arm["mike_gesture_lib"] = ",".join(POSES.keys())
        arm["mike_teach_hands"] = "Mike_TeachHands"
    except Exception:
        pass
    print("HANDS me/you beats", len(beats), "poses", len(POSES))
