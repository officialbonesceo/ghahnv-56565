# Human-like teach hand motions. Tags armature with Mike_TeachHands for reuse.
import math
import bpy
from mathutils import Euler

ARM_L = ("mixamorig:LeftArm", "LeftArm", "mixamorig_LeftArm")
ARM_R = ("mixamorig:RightArm", "RightArm", "mixamorig_RightArm")
FORE_L = ("mixamorig:LeftForeArm", "LeftForeArm")
FORE_R = ("mixamorig:RightForeArm", "RightForeArm")

def _bone(arm, names):
    for n in names:
        pb = arm.pose.bones.get(n)
        if pb is not None:
            return pb
    return None

def _kf(pb, frame, euler_xyz):
    if pb is None:
        return
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = Euler(euler_xyz, "XYZ")
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)

def animate_teach_hands(arm, fps, total):
    if arm is None:
        print("HANDS no arm")
        return
    if not arm.animation_data:
        arm.animation_data_create()

    la = _bone(arm, ARM_L)
    ra = _bone(arm, ARM_R)
    lf = _bone(arm, FORE_L)
    rf = _bone(arm, FORE_R)
    if la is None and ra is None:
        print("HANDS no arm bones")
        return

    rest_l = (0.0, 0.0, 0.0)
    rest_r = (0.0, 0.0, 0.0)
    up_l = (0.0, 0.0, math.radians(70))
    up_r = (0.0, 0.0, math.radians(-70))
    point_r = (math.radians(-25), 0.0, math.radians(-55))
    open_l = (math.radians(-15), 0.0, math.radians(45))
    both_up_l = (0.0, 0.0, math.radians(85))
    both_up_r = (0.0, 0.0, math.radians(-85))

    beats = [
        (0.5, "rest"),
        (3.0, "open_l"),
        (6.0, "rest"),
        (9.0, "point_r"),
        (12.5, "rest"),
        (16.0, "up_r"),
        (19.0, "rest"),
        (23.0, "both"),
        (26.5, "rest"),
        (30.0, "open_l"),
        (33.0, "point_r"),
        (37.0, "up_l"),
        (40.0, "rest"),
    ]

    def pose_for(kind):
        if kind == "rest":
            return rest_l, rest_r, (0, 0, 0), (0, 0, 0)
        if kind == "open_l":
            return open_l, rest_r, (math.radians(-20), 0, 0), (0, 0, 0)
        if kind == "point_r":
            return rest_l, point_r, (0, 0, 0), (math.radians(-30), 0, 0)
        if kind == "up_r":
            return rest_l, up_r, (0, 0, 0), (math.radians(-15), 0, 0)
        if kind == "up_l":
            return up_l, rest_r, (math.radians(-15), 0, 0), (0, 0, 0)
        if kind == "both":
            return both_up_l, both_up_r, (math.radians(-10), 0, 0), (math.radians(-10), 0, 0)
        return rest_l, rest_r, (0, 0, 0), (0, 0, 0)

    for sec, kind in beats:
        f = max(1, int(sec * fps))
        if f > total:
            break
        el, er, efl, efr = pose_for(kind)
        _kf(la, f, el)
        _kf(ra, f, er)
        _kf(lf, f, efl)
        _kf(rf, f, efr)

    el, er, efl, efr = pose_for("rest")
    _kf(la, total, el)
    _kf(ra, total, er)

    try:
        arm["mike_teach_hands"] = "Mike_TeachHands"
    except Exception:
        pass
    print("HANDS keyframed beats", len(beats), "reuse tag Mike_TeachHands")
