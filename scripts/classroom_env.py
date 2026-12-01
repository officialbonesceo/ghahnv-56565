# Classroom — green board with ON-BOARD chalk text (mesh), wood floor, yellow wall.
import math
import bpy

def _solid_tex(name, rgb):
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.new(name, 16, 16, alpha=False)
    r, g, b = rgb
    img.pixels = [r, g, b, 1.0] * (16 * 16)
    try:
        img.pack()
    except Exception:
        pass
    return img

def classroom_mat(name, rgb, roughness=0.9):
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
        board_text_lines = ["What is a Variable?", "score = 0", "name  ->  value"]

    bpy.ops.mesh.primitive_plane_add(size=28, location=(0, 0.8, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(classroom_mat("FloorWood", (0.76, 0.52, 0.28), 0.75))

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4.5, 1.8))
    wall = bpy.context.active_object
    wall.name = "BackWall"
    wall.scale = (8.0, 1.0, 3.8)
    wall.rotation_euler = (math.radians(90), 0, 0)
    wall.data.materials.append(classroom_mat("WallYellow", (0.90, 0.74, 0.40), 0.92))

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.45, 0.50))
    wain = bpy.context.active_object
    wain.name = "Wainscot"
    wain.scale = (7.5, 0.09, 0.50)
    wain.data.materials.append(classroom_mat("WainWood", (0.65, 0.40, 0.15), 0.7))

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.35, 2.15))
    frame = bpy.context.active_object
    frame.name = "BoardFrame"
    frame.scale = (2.70, 0.08, 1.40)
    frame.data.materials.append(classroom_mat("FrameWood", (0.72, 0.48, 0.24), 0.55))

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4.28, 2.20))
    board = bpy.context.active_object
    board.name = "ChalkBoard"
    board.scale = (2.45, 1.0, 1.25)
    board.rotation_euler = (math.radians(90), 0, 0)
    board.data.materials.append(classroom_mat("ChalkGreen", (0.16, 0.45, 0.32), 0.95))
    board["writable"] = True

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.25, 0.82))
    ledge = bpy.context.active_object
    ledge.name = "BoardLedge"
    ledge.scale = (2.55, 0.12, 0.045)
    ledge.data.materials.append(classroom_mat("LedgeWood", (0.75, 0.52, 0.26), 0.5))
    for x, col in ((-0.45, (0.95, 0.95, 0.95)), (0.15, (0.9, 0.3, 0.3)), (0.45, (0.3, 0.4, 0.9))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 4.18, 0.88))
        c = bpy.context.active_object
        c.name = "Chalk"
        c.scale = (0.10, 0.03, 0.02)
        c.data.materials.append(classroom_mat("Chalk_%s" % x, col, 0.8))

    chalk_mat = classroom_mat("ChalkInk", (0.97, 0.97, 0.94), 0.3)
    for i, line in enumerate(board_text_lines[:4]):
        z = 2.70 - i * 0.30
        x = -1.05
        bpy.ops.object.text_add(location=(x, 4.26, z))
        txt = bpy.context.active_object
        txt.name = "BoardText_%d" % i
        txt.data.body = line
        txt.data.size = 0.28 if i == 0 else 0.20
        txt.data.extrude = 0.004
        txt.rotation_euler = (math.radians(90), 0, 0)
        try:
            txt.data.align_x = "LEFT"
        except Exception:
            pass
        if not txt.data.materials:
            txt.data.materials.append(chalk_mat)
        else:
            txt.data.materials[0] = chalk_mat
        try:
            bpy.ops.object.convert(target="MESH")
        except Exception:
            pass

    bpy.ops.object.light_add(type="AREA", location=(2.5, -1.2, 3.5))
    bpy.context.active_object.data.energy = 380
    bpy.context.active_object.data.size = 5.0
    bpy.ops.object.light_add(type="AREA", location=(-2.0, -1.0, 3.0))
    bpy.context.active_object.data.energy = 200
    bpy.context.active_object.data.size = 4.0

    world = bpy.data.worlds.new("ClassroomWorld")
    bpy.context.scene.world = world
    try:
        world.use_nodes = False
    except Exception:
        pass
    world.color = (0.48, 0.42, 0.32)
    print("CLASSROOM board text ON green mesh")
    return board
