"""
Step 2 (runs INSIDE Blender, headless):

  blender -b --python lesson_render.py -- \
      --glb /path/Mikeanim.glb --timeline build/timeline.json --out out/lesson.mp4

Imports the teacher GLB, builds face + gesture controls, keys lip sync,
expressions, blinks and breathing from the timeline, then renders an MP4.
"""
import json
import math
import random
import sys
import os

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from face_shapes import find_rig, face_frame, build_face_shapes
from gestures import ensure_controls, run_action
from lipsync import apply_cues, add_audio_to_scene

EXPRESSIONS = {
    "neutral": {},
    "smile": {"Smile": 0.8, "Brow_Up": 0.2},
    "happy": {"Smile": 1.0, "Brow_Up": 0.3},
    "serious": {"Brow_Down": 0.4},
    "frown": {"Frown": 0.7, "Brow_Down": 0.5},
    "surprised": {"Brow_Up": 1.0},
    "thinking": {"Brow_Down": 0.3, "Frown": 0.2},
}


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = {"glb": None, "timeline": None, "out": "out/lesson.mp4"}
    for i, a in enumerate(argv):
        if a == "--glb":
            out["glb"] = argv[i + 1]
        elif a == "--timeline":
            out["timeline"] = argv[i + 1]
        elif a == "--out":
            out["out"] = argv[i + 1]
    return out


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_teacher(glb_path):
    bpy.ops.import_scene.gltf(filepath=glb_path)
    arm, mesh = find_rig()
    # Keep the imported Mixamo clips in bpy.data, but stop the armature playing one
    # so our keys go into a fresh action instead of overwriting a clip.
    if arm.animation_data:
        arm.animation_data_clear()
    return arm, mesh


def key_expression(mesh, frame, name, ramp=8):
    keys = mesh.data.shape_keys.key_blocks
    target = EXPRESSIONS.get(name, {})
    for shape in ("Smile", "Frown", "Brow_Up", "Brow_Down"):
        if shape not in keys:
            continue
        keys[shape].value = 0.0
        keys[shape].keyframe_insert("value", frame=frame)
        keys[shape].value = target.get(shape, 0.0)
        keys[shape].keyframe_insert("value", frame=frame + ramp)


def key_blinks(mesh, start_frame, end_frame, fps, seed=7):
    rnd = random.Random(seed)
    blink = mesh.data.shape_keys.key_blocks["Blink"]
    f = start_frame + rnd.randint(int(fps * 2), int(fps * 4))
    while f < end_frame:
        for off, val in ((0, 0.0), (3, 1.0), (6, 0.0)):
            blink.value = val
            blink.keyframe_insert("value", frame=f + off)
        f += rnd.randint(int(fps * 2.5), int(fps * 5))


def key_breathing(arm, start_frame, end_frame, fps):
    pb = arm.pose.bones["mixamorig:Spine2"]
    pb.rotation_mode = 'XYZ'
    period = fps * 4  # one breath every 4 seconds
    for f in range(start_frame, end_frame + 1, max(1, period // 8)):
        t = (f - start_frame) / period * 2 * math.pi
        pb.rotation_euler = (0.015 * math.sin(t), 0, 0)
        pb.keyframe_insert("rotation_euler", frame=f)


def key_idle_legs(arm, start_frame, end_frame, fps):
    """Gentle weight shift: hips sway, legs alternate, knees soften. Keeps legs alive."""
    period = fps * 3
    bones = {
        "mixamorig:Hips": lambda t: (0, 0, 0.02 * math.sin(t)),
        "mixamorig:LeftUpLeg": lambda t: (0.03 * math.sin(t), 0, 0),
        "mixamorig:RightUpLeg": lambda t: (-0.03 * math.sin(t), 0, 0),
        "mixamorig:LeftLeg": lambda t: (0.02 * (1 + math.sin(t)), 0, 0),
        "mixamorig:RightLeg": lambda t: (0.02 * (1 - math.sin(t)), 0, 0),
    }
    for name, fn in bones.items():
        if name not in arm.pose.bones:
            continue
        pb = arm.pose.bones[name]
        pb.rotation_mode = 'XYZ'
        for f in range(start_frame, end_frame + 1, max(1, period // 8)):
            t = (f - start_frame) / period * 2 * math.pi
            pb.rotation_euler = fn(t)
            pb.keyframe_insert("rotation_euler", frame=f)


def solid_material(name, rgb):
    """Material whose colour comes from a solid image, so Workbench TEXTURE mode shows it."""
    img = bpy.data.images.new(name + "_img", 4, 4)
    img.pixels = [c for _ in range(16) for c in (rgb[0], rgb[1], rgb[2], 1.0)]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes.active = tex
    mat.diffuse_color = (rgb[0], rgb[1], rgb[2], 1.0)
    return mat


def style_board(text):
    """Black board, white text, fully on screen. Call before the segment loop."""
    import mathutils
    board = bpy.data.objects.get("TeacherBoard")
    if board is None:
        return
    # Move the board to the side so it stays inside the frame
    arm_head, up, fwd, _ = face_frame(bpy.data.objects.get("Armature") or next(o for o in bpy.data.objects if o.type == 'ARMATURE'))
    right = up.cross(fwd).normalized() * -1  # character right (see face_shapes note)
    board.location = arm_head + fwd * 0.3 + right * 0.6 + mathutils.Vector((0, 0, -0.1))
    board.scale = (0.9, 0.9, 0.9)
    # Black board material
    bmat = solid_material("BoardBlack", (0.01, 0.01, 0.01))
    board.data.materials.clear()
    board.data.materials.append(bmat)
    # White text on the board face
    wmat = solid_material("BoardWhite", (1.0, 1.0, 1.0))
    curve = bpy.data.curves.new("BoardText", 'FONT')
    curve.body = text
    curve.size = 0.07
    curve.align_x = 'CENTER'
    curve.materials.append(wmat)
    tobj = bpy.data.objects.new("BoardText", curve)
    tobj.parent = board
    tobj.location = (0.0, 0.0, 0.01)
    bpy.context.scene.collection.objects.link(tobj)


def animate_board_and_camera(arm, fps, last_frame, dolly_m=1.2):
    """Board pops in at start and out near the end. Camera slowly backs away (dolly out)."""
    board = bpy.data.objects.get("TeacherBoard")
    if board is not None:
        full = board.scale.copy()
        zero = (0.001, 0.001, 0.001)
        exit_f = max(2, last_frame - 2 * fps)
        board.scale = zero
        board.keyframe_insert("scale", frame=1)
        board.scale = full
        board.keyframe_insert("scale", frame=12)
        board.keyframe_insert("scale", frame=exit_f)
        board.scale = zero
        board.keyframe_insert("scale", frame=exit_f + 12)
        board.scale = full
    cam = bpy.context.scene.camera
    head, up, fwd, _ = face_frame(arm)
    start = cam.location.copy()
    cam.location = start
    cam.keyframe_insert("location", frame=1)
    cam.location = start + fwd * dolly_m
    cam.keyframe_insert("location", frame=last_frame)


def add_camera(arm, mesh):
    import mathutils
    # Center the camera on the character's real world bounding box, not on a bone
    corners = [mesh.matrix_world @ mathutils.Vector(c) for c in mesh.bound_box]
    lo = mathutils.Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    hi = mathutils.Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    head, up, fwd, _ = face_frame(arm)
    # Upper-body shot: frame chest-up so the face and expressions are readable
    # Horizontal center from the character's real bounding box (the bone position is off to one side)
    center = mathutils.Vector(((lo.x + hi.x) * 0.5, (lo.y + hi.y) * 0.5, head.z - 0.3))
    cam_data = bpy.data.cameras.new("TeacherCam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("TeacherCam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    # Distance so the full body plus margin fits the frame height (Z is up in Blender)
    import math
    vfov = 2 * math.atan((cam_data.sensor_width * 9 / 16) / (2 * cam_data.lens))
    dist = 4.2
    cam.location = mathutils.Vector((center.x, center.y, center.z)) + fwd * dist
    cam.location.z = center.z
    target = bpy.data.objects.new("CamTarget", None)
    target.location = center
    bpy.context.scene.collection.objects.link(target)
    con = cam.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam


def add_lights():
    for name, loc, energy in [("Key", (2, -2, 3), 800), ("Fill", (-2, -1, 2), 300)]:
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = energy
        obj = bpy.data.objects.new(name, data)
        obj.location = loc
        bpy.context.scene.collection.objects.link(obj)


def set_render(fps, out_path, frame_end, width=1280, height=720):
    scene = bpy.context.scene
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = frame_end
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.audio_codec = 'AAC'
    scene.render.filepath = os.path.abspath(out_path)
    # Workbench: fast, works headless without a GPU (Cycles CPU timed out)
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'TEXTURE'


def main():
    a = args()
    if not a["glb"] or not a["timeline"]:
        raise SystemExit("Usage: -- --glb <file.glb> --timeline <timeline.json> --out <mp4>")
    with open(a["timeline"]) as f:
        tl = json.load(f)
    fps = tl["fps"]

    clear_scene()
    arm, mesh = import_teacher(a["glb"])
    build_face_shapes(arm, mesh)
    ensure_controls(arm, mesh)
    add_camera(arm, mesh)
    style_board(tl.get("board_text", tl.get("title", "")))
    add_lights()

    last_frame = 1
    for seg in tl["segments"]:
        f0 = round(seg["start_sec"] * fps) + 1
        dur_f = round(seg["duration_sec"] * fps)
        with open(seg["cues"]) as cf:
            apply_cues(mesh, json.load(cf), f0, fps=fps)
        add_audio_to_scene(seg["audio"], start_frame=f0)
        key_expression(mesh, f0, seg["expression"])
        for act in seg["actions"]:
            run_action(act["do"], f0 + round(act["at"] * fps), round(act["dur"] * fps))
        last_frame = max(last_frame, f0 + dur_f)

    key_blinks(mesh, 1, last_frame, fps)
    key_idle_legs(arm, 1, last_frame, fps)
    animate_board_and_camera(arm, fps, last_frame)
    set_render(fps, a["out"], last_frame, tl.get("width", 1280), tl.get("height", 720))

    os.makedirs(os.path.dirname(os.path.abspath(a["out"])), exist_ok=True)
    bpy.ops.render.render(animation=True)
    print("Rendered:", a["out"])


if __name__ == "__main__":
    main()
