"""Production Mike gestures — Mixamo front-safe only.

Character faces -Y (toward camera). Small Euler angles + strip Agree_Gesture
arm channels so hands never go behind the body. think = cheek FRONT not skull back.
"""
import math
import random
import re
import bpy
from mathutils import Euler

ARM_L = ("mixamorig:LeftArm", "LeftArm")
ARM_R = ("mixamorig:RightArm", "RightArm")
FORE_L = ("mixamorig:LeftForeArm", "LeftForeArm")
FORE_R = ("mixamorig:RightForeArm", "RightForeArm")
HAND_L = ("mixamorig:LeftHand", "LeftHand")
HAND_R = ("mixamorig:RightHand", "RightHand")

def _bone(arm, names):
    for n in names:
        pb = arm.pose.bones.get(n)
        if pb is not None:
            return pb
    return None

def _r(*deg):
    return tuple(math.radians(d) for d in deg)

def _kf(pb, frame, xyz):
    if pb is None:
        return
    pb.rotation_mode = "XYZ"
    x, y, z = xyz
    x = max(math.radians(-85), min(math.radians(25), x))
    y = max(math.radians(-30), min(math.radians(30), y))
    z = max(math.radians(-70), min(math.radians(70), z))
    pb.rotation_euler = Euler((x, y, z), "XYZ")
    pb.keyframe_insert(data_path="rotation_euler", frame=int(frame))

POSES = {
    "rest": (_r(-6, 0, 6), _r(-6, 0, -6), _r(-8, 0, 0), _r(-8, 0, 0)),
    "open": (_r(-15, 0, 22), _r(-15, 0, -22), _r(-12, 0, 0), _r(-12, 0, 0)),
    "wave_r": (_r(-8, 0, 8), _r(-55, 5, -18), _r(-6, 0, 0), _r(-20, 0, 10)),
    "point_self": (_r(-10, 0, 10), _r(-40, 0, -28), _r(-8, 0, 0), _r(-45, 8, 0)),
    "chest_beat": (_r(-10, 0, 10), _r(-42, 0, -25), _r(-8, 0, 0), _r(-50, 5, 0)),
    "point_you": (_r(-10, 0, 8), _r(-60, 0, -12), _r(-6, 0, 0), _r(-28, 0, 0)),
    "point_right": (_r(-8, 0, 6), _r(-30, 0, -48), _r(-6, 0, 0), _r(-20, 0, 0)),
    "point_left": (_r(-30, 0, 48), _r(-8, 0, -6), _r(-20, 0, 0), _r(-6, 0, 0)),
    "point_up": (_r(-8, 0, 8), _r(-18, 0, -15), _r(-6, 0, 0), _r(-55, 0, 0)),
    "point_board": (_r(-10, 0, 6), _r(-35, -3, -30), _r(-6, 0, 0), _r(-25, 0, 0)),
    "raise_45_r": (_r(-8, 0, 6), _r(-48, 0, -32), _r(-6, 0, 0), _r(-15, 0, 0)),
    "raise_both": (_r(-48, 0, 32), _r(-48, 0, -32), _r(-12, 0, 0), _r(-12, 0, 0)),
    "hand_hip": (_r(12, 0, 20), _r(-12, 0, -12), _r(28, 0, 0), _r(-10, 0, 0)),
    "think_jaw": (_r(-8, 0, 8), _r(-48, 8, -18), _r(-6, 0, 0), _r(-40, 12, 0)),
    "shrug": (_r(-25, 0, 32), _r(-25, 0, -32), _r(-20, 0, 0), _r(-20, 0, 0)),
}

RULES = [
    (r"\b(hey|hello|hi|welcome)\b", "wave_r"),
    (r"\b(i'?m|i am|my name|myself)\b", "point_self"),
    (r"\b(i |me\b|mine\b)", "chest_beat"),
    (r"\b(you|your|yours|audience)\b", "point_you"),
    (r"\b(board|example|score|equals|variable|formula|code|box|name)\b", "point_board"),
    (r"\b(think|remember|consider|pause)\b", "think_jaw"),
    (r"\b(important|key|raise)\b", "raise_45_r"),
    (r"\b(both|together|all)\b", "raise_both"),
    (r"\b(maybe|perhaps|depends)\b", "shrug"),
    (r"\b(practice|try|start)\b", "open"),
    (r"\b(bye|thanks|keep learning)\b", "wave_r"),
]

def apply_pose(arm, pose_name, frame):
    pose = POSES.get(pose_name, POSES["rest"])
    la, ra, fl, fr = pose
    _kf(_bone(arm, ARM_L), frame, la)
    _kf(_bone(arm, ARM_R), frame, ra)
    _kf(_bone(arm, FORE_L), frame, fl)
    _kf(_bone(arm, FORE_R), frame, fr)

def _strip_body_arm_fcurves(arm):
    if not arm or not arm.animation_data:
        return 0
    removed = 0
    actions = set()
    if arm.animation_data.action:
        actions.add(arm.animation_data.action)
    for track in arm.animation_data.nla_tracks:
        for strip in track.strips:
            if strip.action:
                actions.add(strip.action)
    for act in actions:
        try:
            fcs = list(getattr(act, "fcurves", []) or [])
        except Exception:
            continue
        for fc in fcs:
            dp = (fc.data_path or "")
            if any(k in dp for k in (
                "LeftArm", "RightArm", "LeftForeArm", "RightForeArm",
                "LeftHand", "RightHand", "LeftShoulder", "RightShoulder",
            )):
                try:
                    act.fcurves.remove(fc)
                    removed += 1
                except Exception:
                    try:
                        fc.mute = True
                        removed += 1
                    except Exception:
                        pass
    print("HANDS stripped arm fcurves", removed)
    return removed

def _hand_in_front(arm, side="R"):
    hips = _bone(arm, ("mixamorig:Hips", "Hips"))
    hand = _bone(arm, HAND_R if side == "R" else HAND_L)
    if not hips or not hand:
        return True
    try:
        bpy.context.view_layer.update()
        hw = (arm.matrix_world @ hand.matrix).to_translation()
        pw = (arm.matrix_world @ hips.matrix).to_translation()
        return hw.y <= pw.y + 0.15
    except Exception:
        return True

def _script_to_beats(script, total_sec, seed=None):
    if seed is not None:
        random.seed(seed)
    text = (script or "").strip()
    if not text:
        return [(0.3, "wave_r"), (2.0, "open"), (total_sec * 0.5, "point_you"), (total_sec - 1.0, "wave_r")]
    chunks = re.split(r"(?<=[.!?])\s+|\n+", text)
    chunks = [c.strip() for c in chunks if c.strip()] or [text]
    weights = [max(1, len(c.split())) for c in chunks]
    total_w = sum(weights) or 1
    beats = [(0.15, "rest"), (0.7 + random.uniform(-0.1, 0.12), "wave_r")]
    t = 0.35
    for chunk, w in zip(chunks, weights):
        dur = (w / total_w) * max(1.0, total_sec - 2.2)
        low = chunk.lower()
        pose = "open"
        for pat, p in RULES:
            if re.search(pat, low):
                pose = p
                break
        jt = t + random.uniform(0.12, min(0.75, dur * 0.32))
        beats.append((jt, pose))
        if pose == "chest_beat":
            beats.append((jt + 0.25, "point_self"))
            beats.append((jt + 0.5, "open"))
        t += dur
    beats.append((max(t, total_sec - 1.1), "wave_r"))
    beats.append((total_sec - 0.2, "rest"))
    beats.sort(key=lambda x: x[0])
    cleaned, last_t = [], -99
    for sec, name in beats:
        if sec - last_t < 0.32 and cleaned and cleaned[-1][1] == name:
            continue
        cleaned.append((sec, name))
        last_t = sec
    return cleaned

def animate_teach_hands(arm, fps, total, script=None, topic=None):
    if arm is None:
        print("HANDS no arm")
        return
    if not arm.animation_data:
        arm.animation_data_create()
    _strip_body_arm_fcurves(arm)
    for names in (ARM_L, ARM_R, FORE_L, FORE_R):
        pb = _bone(arm, names)
        if pb is not None:
            pb.rotation_mode = "XYZ"
    total_sec = max(1.0, total / float(fps))
    seed = hash((script or "") + (topic or "")) % (2**32)
    beats = _script_to_beats(script or "", total_sec, seed=seed)
    for sec, name in beats:
        f = max(1, int(sec * fps))
        if f > total:
            break
        apply_pose(arm, name, f)
        if name in ("think_jaw", "point_self", "chest_beat"):
            try:
                bpy.context.scene.frame_set(f)
                bpy.context.view_layer.update()
                if not _hand_in_front(arm, "R"):
                    print("HANDS auto-correct", name, "f", f, "-> open")
                    apply_pose(arm, "open", f)
            except Exception as e:
                print("HANDS validate skip", e)
        print("HAND", name, "f", f)
    apply_pose(arm, "rest", total)
    try:
        arm["mike_gesture_lib"] = ",".join(POSES.keys())
        arm["mike_teach_hands"] = "prod_front_v19"
    except Exception:
        pass
    print("HANDS prod_front_v19 beats", len(beats), "seed", seed)
