# Mike mono stage (LOCKED production look)
# - Environment + board + props: black / grey mono
# - Mike character: keeps full color textures (not desaturated here)
# - Board floats as a prop (mono grey slate, NOT green chalk)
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
    """LOCKED: mono void stage + floating mono board (not green classroom)."""
    if board_text_lines is None:
        board_text_lines = ["Mike's Class", "Key idea"]

    # Dark mono floor
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0.8, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(classroom_mat("MonoFloor", (0.07, 0.07, 0.08), 0.88))

    # Dark mono back
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4.2, 1.6))
    wall = bpy.context.active_object
    wall.name = "BackWall"
    wall.scale = (12.0, 1.0, 5.0)
    wall.rotation_euler = (math.radians(90), 0, 0)
    wall.data.materials.append(classroom_mat("MonoBack", (0.09, 0.09, 0.10), 0.92))

    # Floating mono board (grey slate) — animates as prop in director timeline
    bpy.ops.mesh.primitive_cube_add(size=1, location=(1.15, 2.6, 1.55))
    frame = bpy.context.active_object
    frame.name = "BoardFrame"
    frame.scale = (1.05, 0.04, 0.78)
    frame.data.materials.append(classroom_mat("BoardFrameMono", (0.22, 0.22, 0.24), 0.55))

    bpy.ops.mesh.primitive_plane_add(size=1, location=(1.15, 2.55, 1.55))
    board = bpy.context.active_object
    board.name = "ChalkBoard"
    board.scale = (0.95, 1.0, 0.70)
    board.rotation_euler = (math.radians(90), 0, 0)
    # mono grey — NOT green
    board.data.materials.append(classroom_mat("BoardMono", (0.16, 0.16, 0.18), 0.9))
    board["writable"] = True

    chalk_mat = classroom_mat("ChalkInk", (0.92, 0.92, 0.94), 0.3)
    for i, line in enumerate(board_text_lines[:4]):
        z = 1.95 - i * 0.22
        bpy.ops.object.text_add(location=(0.55, 2.52, z))
        txt = bpy.context.active_object
        txt.name = "BoardText_%d" % i
        txt.data.body = str(line)[:42]
        txt.data.size = 0.14 if i == 0 else 0.10
        txt.data.extrude = 0.003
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

    # Soft key + fill (studio mono)
    bpy.ops.object.light_add(type="AREA", location=(2.0, -2.5, 3.2))
    bpy.context.active_object.data.energy = 420
    bpy.context.active_object.data.size = 5.5
    bpy.ops.object.light_add(type="AREA", location=(-2.2, -1.8, 2.6))
    bpy.context.active_object.data.energy = 220
    bpy.context.active_object.data.size = 4.5
    bpy.ops.object.light_add(type="AREA", location=(0.0, 1.0, 4.0))
    bpy.context.active_object.data.energy = 140
    bpy.context.active_object.data.size = 7.0

    world = bpy.data.worlds.new("MonoWorld")
    bpy.context.scene.world = world
    try:
        world.use_nodes = False
    except Exception:
        pass
    world.color = (0.05, 0.05, 0.06)
    print("MONO_STAGE env ok (grey board)")
    return board


def build_studio(board_text_lines=None):
    """Same mono void (alias)."""
    return build_classroom(board_text_lines)
