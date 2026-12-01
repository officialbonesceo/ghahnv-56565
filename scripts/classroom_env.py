# Classroom env — solid-color IMAGE textures so Workbench TEXTURE shows them (not white).
import math
import bpy
from mathutils import Vector

def _solid_tex(name, rgb):
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.new(name, 8, 8, alpha=False)
    r, g, b = rgb
    pix = []
    for _ in range(8 * 8):
        pix.extend([r, g, b, 1.0])
    img.pixels = pix
    try:
        img.pack()
    except Exception:
        pass
    return img

def classroom_mat(name, rgb, roughness=0.85):
    m = bpy.data.materials.new(name=name)
    try:
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = _solid_tex(name + "_img", rgb)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        try:
            bsdf.inputs["Roughness"].default_value = roughness
        except Exception:
            pass
    except Exception:
        try:
            m.use_nodes = False
        except Exception:
            pass
        m.diffuse_color = (*rgb, 1.0)
    return m

def build_classroom(board_text_lines=None):
    if board_text_lines is None:
        board_text_lines = ["What is a Variable?", "score = 0", "name -> value"]

    bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 0.5, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(classroom_mat("FloorWood", (0.78, 0.55, 0.30), 0.7))

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4.2, 1.7))
    wall = bpy.context.active_object
    wall.name = "BackWall"
    wall.scale = (7.0, 1.0, 3.5)
    wall.rotation_euler = (math.radians(90), 0, 0)
    wall.data.materials.append(classroom_mat("WallYellow", (0.92, 0.76, 0.42), 0.9))

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.15, 0.48))
    wain = bpy.context.active_object
    wain.name = "Wainscot"
    wain.scale = (6.5, 0.08, 0.48)
    wain.data.materials.append(classroom_mat("WainWood", (0.68, 0.42, 0.16), 0.65))

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.05, 2.05))
    frame = bpy.context.active_object
    frame.name = "BoardFrame"
    frame.scale = (2.55, 0.07, 1.35)
    frame.data.materials.append(classroom_mat("FrameWood", (0.75, 0.52, 0.26), 0.55))

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.98, 2.10))
    board = bpy.context.active_object
    board.name = "ChalkBoard"
    board.scale = (2.35, 1.0, 1.20)
    board.rotation_euler = (math.radians(90), 0, 0)
    board.data.materials.append(classroom_mat("ChalkGreen", (0.18, 0.48, 0.34), 0.95))
    board["writable"] = True

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 3.95, 0.78))
    ledge = bpy.context.active_object
    ledge.name = "BoardLedge"
    ledge.scale = (2.45, 0.11, 0.04)
    ledge.data.materials.append(classroom_mat("LedgeWood", (0.78, 0.55, 0.28), 0.5))

    for x, col in ((-0.4, (0.95, 0.95, 0.95)), (0.2, (0.92, 0.32, 0.32)), (0.5, (0.3, 0.42, 0.9))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 3.88, 0.84))
        chalk = bpy.context.active_object
        chalk.name = "Chalk"
        chalk.scale = (0.09, 0.03, 0.02)
        chalk.data.materials.append(classroom_mat("Chalk_%s" % x, col, 0.8))

    z0 = 2.55
    for i, line in enumerate(board_text_lines[:4]):
        bpy.ops.object.text_add(location=(-1.85, 3.96, z0 - i * 0.32))
        txt = bpy.context.active_object
        txt.name = "BoardText_%d" % i
        txt.data.body = line
        txt.data.size = 0.26 if i == 0 else 0.18
        txt.data.extrude = 0.003
        txt.rotation_euler = (math.radians(90), 0, 0)
        try:
            txt.data.align_x = "LEFT"
        except Exception:
            pass
        txt.data.materials.append(classroom_mat("ChalkInk", (0.96, 0.96, 0.93), 0.35))

    bpy.ops.object.light_add(type="AREA", location=(2.8, -1.5, 3.4))
    bpy.context.active_object.data.energy = 400
    bpy.context.active_object.data.size = 5.5
    bpy.ops.object.light_add(type="AREA", location=(-2.2, -1.2, 2.9))
    bpy.context.active_object.data.energy = 200
    bpy.context.active_object.data.size = 4.5

    world = bpy.data.worlds.new("ClassroomWorld")
    bpy.context.scene.world = world
    try:
        world.use_nodes = False
    except Exception:
        pass
    world.color = (0.50, 0.44, 0.32)

    print("CLASSROOM ok board@Y=4 green textured")
    return board
