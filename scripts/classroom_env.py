# Classroom environment (replaces dark void). Does not move Mike or change his look.
import math
import bpy
from mathutils import Vector

def classroom_mat(name, color, roughness=0.85):
    m = bpy.data.materials.new(name=name)
    try:
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        try:
            bsdf.inputs["Roughness"].default_value = roughness
        except Exception:
            pass
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    except Exception:
        try:
            m.use_nodes = False
        except Exception:
            pass
        m.diffuse_color = (*color, 1.0)
    return m

def build_classroom(board_text_lines=None):
    """Warm classroom: yellow walls, wood wainscot, green writable board, wood floor."""
    if board_text_lines is None:
        board_text_lines = ["What is a Variable?", "score = 0", "A named box for data"]

    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(classroom_mat("FloorWood", (0.82, 0.62, 0.38), 0.7))

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.2, 1.6))
    wall = bpy.context.active_object
    wall.name = "BackWall"
    wall.scale = (6.0, 1.0, 3.2)
    wall.rotation_euler = (math.radians(90), 0, 0)
    wall.data.materials.append(classroom_mat("WallYellow", (0.93, 0.78, 0.45), 0.9))

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 3.15, 0.45))
    wain = bpy.context.active_object
    wain.name = "Wainscot"
    wain.scale = (5.8, 0.08, 0.45)
    wain.data.materials.append(classroom_mat("WainWood", (0.72, 0.45, 0.18), 0.65))

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 3.05, 1.85))
    frame = bpy.context.active_object
    frame.name = "BoardFrame"
    frame.scale = (2.35, 0.06, 1.25)
    frame.data.materials.append(classroom_mat("FrameWood", (0.78, 0.55, 0.28), 0.55))

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 2.98, 1.90))
    board = bpy.context.active_object
    board.name = "ChalkBoard"
    board.scale = (2.15, 1.0, 1.10)
    board.rotation_euler = (math.radians(90), 0, 0)
    board.data.materials.append(classroom_mat("ChalkGreen", (0.22, 0.52, 0.38), 0.95))
    board["writable"] = True

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 2.95, 0.72))
    ledge = bpy.context.active_object
    ledge.name = "BoardLedge"
    ledge.scale = (2.25, 0.10, 0.04)
    ledge.data.materials.append(classroom_mat("LedgeWood", (0.80, 0.58, 0.30), 0.5))

    for x, col in ((-0.35, (0.95, 0.95, 0.95)), (0.25, (0.9, 0.35, 0.35)), (0.55, (0.35, 0.45, 0.9))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 2.88, 0.78))
        chalk = bpy.context.active_object
        chalk.name = "Chalk"
        chalk.scale = (0.08, 0.025, 0.02)
        chalk.data.materials.append(classroom_mat("Chalk_%s" % x, col, 0.8))

    z0 = 2.35
    for i, line in enumerate(board_text_lines[:5]):
        bpy.ops.object.text_add(location=(-1.7, 2.96, z0 - i * 0.28))
        txt = bpy.context.active_object
        txt.name = "BoardText_%d" % i
        txt.data.body = line
        txt.data.size = 0.22 if i == 0 else 0.16
        txt.data.extrude = 0.002
        txt.rotation_euler = (math.radians(90), 0, 0)
        try:
            txt.data.align_x = "LEFT"
        except Exception:
            pass
        txt.data.materials.append(classroom_mat("ChalkInk", (0.95, 0.95, 0.92), 0.4))

    bpy.ops.object.light_add(type="AREA", location=(2.5, -2.0, 3.2))
    bpy.context.active_object.data.energy = 350
    bpy.context.active_object.data.size = 5.0
    bpy.ops.object.light_add(type="AREA", location=(-2.0, -1.5, 2.8))
    bpy.context.active_object.data.energy = 180
    bpy.context.active_object.data.size = 4.0

    world = bpy.data.worlds.new("ClassroomWorld")
    bpy.context.scene.world = world
    try:
        world.use_nodes = False
    except Exception:
        pass
    world.color = (0.55, 0.48, 0.35)

    print("CLASSROOM built, board writable + text lines", len(board_text_lines))
    return board
