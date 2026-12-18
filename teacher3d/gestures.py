"""
Teaching gestures for the uploaded teacher, driven by IK targets.

Each hand has an IK target empty; keyframing the empty moves the hand, and
the elbow pole keeps the arm bent naturally. Left and right are taken from
the real shoulder bone positions, so they are correct for this character.

Actions (all keyed on the timeline):
  idle, point_left, point_right, point_board, write_board,
  explain_hands, think, open_arms
Run inside Blender after rigging.
"""
import bpy
from mathutils import Vector
from face_shapes import find_rig, face_frame

BOARD_NAME = "TeacherBoard"


def _axes(arm):
    """Character-relative axes in world space, computed from bones."""
    head, up, fwd, _ = face_frame(arm)
    to_world = arm.matrix_world
    sR = to_world @ arm.data.bones["mixamorig:RightArm"].head_local
    sL = to_world @ arm.data.bones["mixamorig:LeftArm"].head_local
    char_right = (sR - sL).normalized()
    shoulder_mid = (sR + sL) * 0.5
    return {
        "head": head, "up": up, "fwd": fwd, "char_right": char_right,
        "shoulder_R": sR, "shoulder_L": sL, "shoulder_mid": shoulder_mid,
    }


def _empty(name, collection):
    obj = bpy.data.objects.get(name)
    if obj is None:
        obj = bpy.data.objects.new(name, None)
        obj.empty_display_type = 'PLAIN_AXES'
        obj.empty_display_size = 0.05
        collection.objects.link(obj)
    return obj


def ensure_controls(arm, mesh):
    """Create board, look target, IK hand targets, elbow poles and constraints."""
    scene = bpy.context.scene
    ax = _axes(arm)
    coll = scene.collection

    # Board: plane in front of the teacher, on the character's right
    board = bpy.data.objects.get(BOARD_NAME)
    if board is None:
        mesh_data = bpy.data.meshes.new(BOARD_NAME + "_mesh")
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
        bm.to_mesh(mesh_data)
        bm.free()
        board = bpy.data.objects.new(BOARD_NAME, mesh_data)
        coll.objects.link(board)
        # Stand the board up and face it toward the teacher
        board.rotation_euler = (1.5708, 0, 0)
        board.scale = (0.9, 0.9, 0.9)
    # Board sits beside the teacher (not between teacher and camera) so it never blocks the view
    board.location = (ax["head"] + ax["fwd"] * 0.35
                      + ax["char_right"] * 0.75 + ax["up"] * -0.1)

    look = _empty("LookTarget", coll)
    look.location = ax["head"] + ax["fwd"] * 2.0

    for side, bone_name, sign in [("R", "mixamorig:RightHand", 1),
                                  ("L", "mixamorig:LeftHand", -1)]:
        target = _empty(f"IK_{side}", coll)
        target.location = ax["shoulder_" + side] + ax["fwd"] * 0.3
        pole = _empty(f"Pole_{side}", coll)
        pole.location = ax["shoulder_" + side] + ax["up"] * -0.3 - ax["fwd"] * 0.4

        pb = arm.pose.bones[bone_name]
        if not any(c.type == 'IK' for c in pb.constraints):
            ik = pb.constraints.new('IK')
            ik.target = target
            ik.chain_count = 3
            ik.pole_target = pole
            ik.pole_angle = 0.0
            ik.influence = 0.0

    head_pb = arm.pose.bones["mixamorig:Head"]
    if not any(c.type == 'DAMPED_TRACK' for c in head_pb.constraints):
        dt = head_pb.constraints.new('DAMPED_TRACK')
        dt.target = look
        dt.track_axis = 'TRACK_Y'   # if the head faces away, change to TRACK_NEGATIVE_Y
        dt.influence = 0.0

    return ax


def _key(obj, frame, pos):
    obj.location = pos
    obj.keyframe_insert(data_path="location", frame=frame)


def _ik_on(arm, side, frame, influence):
    pb = arm.pose.bones[f"mixamorig:{'Right' if side == 'R' else 'Left'}Hand"]
    ik = next(c for c in pb.constraints if c.type == 'IK')
    ik.influence = influence
    ik.keyframe_insert(data_path="influence", frame=frame)


def _look(arm, frame, influence):
    head_pb = arm.pose.bones["mixamorig:Head"]
    dt = next(c for c in head_pb.constraints if c.type == 'DAMPED_TRACK')
    dt.influence = influence
    dt.keyframe_insert(data_path="influence", frame=frame)


def _hold_hand(arm, side, frame, pos, obj_target):
    _key(obj_target, frame, pos)


def _targets(arm, ax):
    return {"R": bpy.data.objects["IK_R"], "L": bpy.data.objects["IK_L"]}


def act_point_right(arm, ax, f0, dur):
    t = _targets(arm, ax)
    far = ax["shoulder_R"] + ax["char_right"] * 0.75 + ax["up"] * 0.05
    _key(t["R"], f0, t["R"].location.copy())
    _key(t["R"], f0 + 12, far)
    _key(t["R"], f0 + dur, far)
    _ik_on(arm, "R", f0, 0.0); _ik_on(arm, "R", f0 + 12, 1.0)
    _ik_on(arm, "R", f0 + dur, 1.0); _ik_on(arm, "R", f0 + dur + 12, 0.0)
    _look(arm, f0, 0.0); _look(arm, f0 + 12, 1.0)
    _look(arm, f0 + dur, 1.0); _look(arm, f0 + dur + 12, 0.0)
    _key(t["R"], f0 + dur + 12, far)


def act_point_left(arm, ax, f0, dur):
    t = _targets(arm, ax)
    far = ax["shoulder_L"] - ax["char_right"] * 0.75 + ax["up"] * 0.05
    _key(t["L"], f0, t["L"].location.copy())
    _key(t["L"], f0 + 12, far)
    _key(t["L"], f0 + dur, far)
    _key(t["L"], f0 + dur + 12, far)
    _ik_on(arm, "L", f0, 0.0); _ik_on(arm, "L", f0 + 12, 1.0)
    _ik_on(arm, "L", f0 + dur, 1.0); _ik_on(arm, "L", f0 + dur + 12, 0.0)
    _look(arm, f0, 0.0); _look(arm, f0 + 12, 1.0)
    _look(arm, f0 + dur, 1.0); _look(arm, f0 + dur + 12, 0.0)


def act_point_board(arm, ax, f0, dur):
    t = _targets(arm, ax)
    board = bpy.data.objects[BOARD_NAME]
    spot = board.location + ax["up"] * 0.05
    _key(t["R"], f0, t["R"].location.copy())
    _key(t["R"], f0 + 15, spot)
    _key(t["R"], f0 + dur + 15, spot)
    _ik_on(arm, "R", f0, 0.0); _ik_on(arm, "R", f0 + 15, 1.0)
    _ik_on(arm, "R", f0 + dur + 15, 1.0); _ik_on(arm, "R", f0 + dur + 30, 0.0)
    _look(arm, f0, 0.0); _look(arm, f0 + 15, 1.0); _look(arm, f0 + dur + 30, 0.0)


def act_write_board(arm, ax, f0, dur):
    """Hand traces a zig-zag across the board, one stroke per 0.4 s."""
    t = _targets(arm, ax)
    board = bpy.data.objects[BOARD_NAME]
    base = board.location
    right = ax["char_right"]
    up = ax["up"]
    _ik_on(arm, "R", f0, 1.0)
    _look(arm, f0, 1.0)
    strokes = max(1, dur // 12)
    for i in range(strokes):
        f = f0 + i * 12
        side = (i % 2) * 2 - 1
        pos = base + right * (0.2 * side) + up * (0.1 + 0.05 * (i % 3))
        _key(t["R"], f, pos)
    _ik_on(arm, "R", f0 + dur + 12, 0.0)


def act_explain_hands(arm, ax, f0, dur):
    """Both hands open in front of the chest and alternate, like explaining."""
    t = _targets(arm, ax)
    chest = ax["shoulder_mid"] + ax["up"] * -0.25 + ax["fwd"] * 0.35
    for side, sign in (("R", 1), ("L", -1)):
        _ik_on(arm, side, f0, 1.0)
        _ik_on(arm, side, f0 + dur + 12, 0.0)
    beats = max(2, dur // 24)
    for i in range(beats + 1):
        f = f0 + i * (dur // beats)
        offset = ax["char_right"] * (0.18 if i % 2 == 0 else -0.05)
        _key(t["R"], f, chest + offset + ax["up"] * (0.05 * (i % 2)))
        _key(t["L"], f, chest - offset + ax["up"] * (0.05 * ((i + 1) % 2)))
    _look(arm, f0, 0.0)


def act_think(arm, ax, f0, dur):
    t = _targets(arm, ax)
    chin = ax["head"] + ax["up"] * -0.1 + ax["fwd"] * 0.08
    _key(t["R"], f0, t["R"].location.copy())
    _key(t["R"], f0 + 15, chin + ax["char_right"] * 0.05)
    _key(t["R"], f0 + dur + 15, chin + ax["char_right"] * 0.05)
    _ik_on(arm, "R", f0, 0.0); _ik_on(arm, "R", f0 + 15, 1.0)
    _ik_on(arm, "R", f0 + dur + 15, 1.0); _ik_on(arm, "R", f0 + dur + 30, 0.0)


def act_open_arms(arm, ax, f0, dur):
    t = _targets(arm, ax)
    for side, sign in (("R", 1), ("L", -1)):
        pos = ax["shoulder_mid"] + ax["char_right"] * (0.5 * sign) + ax["up"] * 0.1 + ax["fwd"] * 0.2
        _ik_on(arm, side, f0, 0.0); _ik_on(arm, side, f0 + 15, 1.0)
        _ik_on(arm, side, f0 + dur + 15, 1.0); _ik_on(arm, side, f0 + dur + 30, 0.0)
        _key(t[side], f0, t[side].location.copy())
        _key(t[side], f0 + 15, pos)
        _key(t[side], f0 + dur + 15, pos)


ACTIONS = {
    "point_right": act_point_right,
    "point_left": act_point_left,
    "point_board": act_point_board,
    "write_board": act_write_board,
    "explain_hands": act_explain_hands,
    "think": act_think,
    "open_arms": act_open_arms,
}


def run_action(name, frame_start, duration_frames):
    arm, _ = find_rig()
    ax = _axes(arm)
    ACTIONS[name](arm, ax, frame_start, duration_frames)
