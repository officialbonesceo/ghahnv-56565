"""Script-driven Mike teach gestures — no fixed beat table.
Parses script text: I/me -> self/chest, you -> camera, board words -> point_board, etc.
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

RULES = [
    (r"\b(hey|hello|hi|welcome)\b", "wave_r"),
    (r"\b(i'?m|i am|my name|myself)\b", "point_self"),
    (r"\b(i |me\b|mine\b)", "chest_beat"),
    (r"\b(you|your|yours|audience)\b", "point_you"),
    (r"\b(board|example|score|equals|variable|formula|code|box|name)\b", "point_board"),
    (r"\b(think|remember|consider|pause)\b", "think_jaw"),
    (r"\b(important|key|remember this|raise)\b", "raise_45_r"),
    (r"\b(both|together|all)\b", "raise_both"),
    (r"\b(maybe|perhaps|depends|shrug)\b", "shrug"),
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

def _script_to_beats(script, total_sec, seed=None):
    if seed is not None:
        random.seed(seed)
    text = (script or "").strip()
    if not text:
        return [(0.3, "wave_r"), (2.0, "open"), (total_sec * 0.5, "point_you"), (total_sec - 1.0, "wave_r")]
    chunks = re.split(r"(?<=[.!?])\s+|\n+", text)
    chunks = [c.strip() for c in chunks if c.strip()]
    if not chunks:
        chunks = [text]
    weights = [max(1, len(c.split())) for c in chunks]
    total_w = sum(weights) or 1
    beats = []
    t = 0.4
    beats.append((0.2, "rest"))
    beats.append((0.8 + random.uniform(-0.15, 0.2), "wave_r"))
    for chunk, w in zip(chunks, weights):
        dur = (w / total_w) * max(1.0, total_sec - 2.5)
        low = chunk.lower()
        pose = "open"
        for pat, p in RULES:
            if re.search(pat, low):
                pose = p
                break
        jt = t + random.uniform(0.15, min(0.9, dur * 0.35))
        beats.append((jt, pose))
        if pose == "chest_beat":
            beats.append((jt + 0.25, "point_self"))
            beats.append((jt + 0.5, "chest_beat"))
        elif pose == "point_you" and random.random() < 0.35:
            beats.append((jt + random.uniform(0.6, 1.2), "open"))
        t += dur
    beats.append((max(t, total_sec - 1.2), "wave_r"))
    beats.append((total_sec - 0.3, "rest"))
    beats.sort(key=lambda x: x[0])
    cleaned, last_t = [], -99
    for sec, name in beats:
        if sec - last_t < 0.35 and cleaned and cleaned[-1][1] == name:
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
    total_sec = max(1.0, total / float(fps))
    seed_src = (script or "") + (topic or "")
    seed = hash(seed_src) % (2**32)
    beats = _script_to_beats(script or "", total_sec, seed=seed)
    for sec, name in beats:
        f = max(1, int(sec * fps))
        if f > total:
            break
        apply_pose(arm, name, f)
        print("HAND", name, "f", f, "t", round(sec, 2))
    apply_pose(arm, "rest", total)
    try:
        arm["mike_gesture_lib"] = ",".join(POSES.keys())
        arm["mike_teach_hands"] = "Mike_TeachHands_script"
        arm["mike_gesture_seed"] = str(seed)
    except Exception:
        pass
    print("HANDS script-driven beats", len(beats), "poses", len(POSES), "seed", seed)
