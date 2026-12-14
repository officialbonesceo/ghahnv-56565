# Mike's classroom — layout matches 9:16 teaching scene research
# Layers: wall (top) → board on wall → floor (bottom ~28%) → character on floor line
# Palette: cream #FFF6E5, chalk #2E7D32, wood #8A5A2B, floor #D9A45B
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
    """Mike's class: board ON the wall, floor for feet, side desks clear of teacher."""
    if board_text_lines is None:
        board_text_lines = ["Mike's Class", "Key idea", "Remember for exam"]

    bpy.ops.mesh.primitive_plane_add(size=28, location=(0, 0.6, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(classroom_mat("FloorWood", (0.85, 0.64, 0.36), 0.78))

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4.5, 1.85))
    wall = bpy.context.active_object
    wall.name = "BackWall"
    wall.scale = (9.0, 1.0, 4.0)
    wall.rotation_euler = (math.radians(90), 0, 0)
    wall.data.materials.append(classroom_mat("WallCream", (0.98, 0.93, 0.82), 0.94))

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.42, 0.42))
    wain = bpy.context.active_object
    wain.name = "Wainscot"
    wain.scale = (8.5, 0.08, 0.42)
    wain.data.materials.append(classroom_mat("WainWood", (0.54, 0.35, 0.17), 0.7))

    for name, x in (("WindowL", -3.2), ("WindowR", 3.2)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 4.40, 2.55))
        win = bpy.context.active_object
        win.name = name
        win.scale = (0.95, 0.06, 1.15)
        win.data.materials.append(classroom_mat(name + "Glass", (0.75, 0.91, 1.0), 0.3))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 4.44, 2.55))
        fr = bpy.context.active_object
        fr.name = name + "Frame"
        fr.scale = (1.05, 0.04, 1.25)
        fr.data.materials.append(classroom_mat(name + "Frm", (0.54, 0.35, 0.17), 0.55))

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.32, 2.55))
    frame = bpy.context.active_object
    frame.name = "BoardFrame"
    frame.scale = (3.55, 0.07, 1.55)
    frame.data.materials.append(classroom_mat("FrameWood", (0.54, 0.35, 0.17), 0.55))

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4.25, 2.58))
    board = bpy.context.active_object
    board.name = "ChalkBoard"
    board.scale = (3.35, 1.0, 1.40)
    board.rotation_euler = (math.radians(90), 0, 0)
    board.data.materials.append(classroom_mat("ChalkGreen", (0.18, 0.49, 0.20), 0.95))
    board["writable"] = True

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 4.22, 1.12))
    ledge = bpy.context.active_object
    ledge.name = "BoardLedge"
    ledge.scale = (3.45, 0.11, 0.04)
    ledge.data.materials.append(classroom_mat("LedgeWood", (0.60, 0.40, 0.20), 0.5))

    chalk_mat = classroom_mat("ChalkInk", (0.98, 0.98, 0.96), 0.25)
    for i, line in enumerate(board_text_lines[:4]):
        z = 3.15 - i * 0.34
        x = -1.45
        bpy.ops.object.text_add(location=(x, 4.24, z))
        txt = bpy.context.active_object
        txt.name = "BoardText_%d" % i
        txt.data.body = str(line)[:48]
        txt.data.size = 0.26 if i == 0 else 0.15
        txt.data.extrude = 0.005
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

    for name, x in (("DeskL", -2.4), ("DeskR", 2.4)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 1.8, 0.35))
        desk = bpy.context.active_object
        desk.name = name
        desk.scale = (0.85, 0.55, 0.35)
        desk.data.materials.append(classroom_mat(name + "Wood", (0.79, 0.56, 0.29), 0.65))

    bpy.ops.object.light_add(type="AREA", location=(2.2, -1.5, 3.6))
    bpy.context.active_object.data.energy = 320
    bpy.context.active_object.data.size = 5.5
    bpy.ops.object.light_add(type="AREA", location=(-2.0, -1.2, 3.2))
    bpy.context.active_object.data.energy = 180
    bpy.context.active_object.data.size = 4.5
    bpy.ops.object.light_add(type="AREA", location=(0.0, 2.0, 3.8))
    bpy.context.active_object.data.energy = 120
    bpy.context.active_object.data.size = 6.0

    world = bpy.data.worlds.new("ClassroomWorld")
    bpy.context.scene.world = world
    try:
        world.use_nodes = False
    except Exception:
        pass
    world.color = (0.55, 0.50, 0.42)
    print("CLASSROOM Mike class env ok")
    return board


def build_studio(board_text_lines=None):
    """Tripo-style dark soft studio (secondary env)."""
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 1.0, 0))
    fl = bpy.context.active_object
    fl.name = "StudioFloor"
    fl.data.materials.append(classroom_mat("StudioFloor", (0.07, 0.07, 0.08), 0.85))
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 4.0, 1.5))
    bk = bpy.context.active_object
    bk.name = "StudioBack"
    bk.rotation_euler = (math.radians(90), 0, 0)
    bk.data.materials.append(classroom_mat("StudioBack", (0.10, 0.10, 0.11), 0.9))
    for loc, e, sz in (
        ((1.8, -3.0, 3.5), 450, 6.0),
        ((-2.0, -2.5, 2.8), 300, 5.5),
        ((0.0, -1.0, 4.5), 220, 7.0),
    ):
        bpy.ops.object.light_add(type="AREA", location=loc)
        bpy.context.active_object.data.energy = e
        bpy.context.active_object.data.size = sz
    bpy.ops.object.light_add(type="SUN", location=(1.5, -3, 5))
    bpy.context.active_object.data.energy = 2.0
    bpy.context.active_object.rotation_euler = (math.radians(48), math.radians(10), 0)
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    try:
        world.use_nodes = False
    except Exception:
        pass
    world.color = (0.06, 0.06, 0.07)
    print("STUDIO env ok")
    return None
