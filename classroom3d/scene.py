"""Blender scene (bpy 4.2): seated class facing the board, blocky Mike teaching. All built in code, no asset files.
python scene.py -- timeline.json FRAMEDIR all|f1,f2"""
import bpy, json, math, os, random, sys
from mathutils import Vector

tl_path, FRAMES, MODE = sys.argv[sys.argv.index("--") + 1:][:3]
tl = json.load(open(tl_path))
FPS, SEGS = tl["fps"], tl["segs"]
LAST = int(tl["total"] * FPS)
rng = random.Random(tl["seed"])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
R = math.radians

MATS = {}
def mat(rgb, rough=0.7, emit=0.0):
    key = (tuple(rgb), rough, emit)
    if key not in MATS:
        m = bpy.data.materials.new("m")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        lin = tuple(c ** 2.2 for c in rgb)
        b.inputs["Base Color"].default_value = (*lin, 1)
        b.inputs["Roughness"].default_value = rough
        if emit:
            b.inputs["Emission Color"].default_value = (*lin, 1)
            b.inputs["Emission Strength"].default_value = emit
        MATS[key] = m
    return MATS[key]

def link(o, parent=None, loc=(0, 0, 0)):
    sc.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    return o

def empty(parent=None, loc=(0, 0, 0)):
    return link(bpy.data.objects.new("e", None), parent, loc)

BOXES = {}
def box(size, col, parent=None, loc=(0, 0, 0), bev=0.04, rough=0.7):
    key = (tuple(size), tuple(col), bev, rough)
    if key not in BOXES:
        sx, sy, sz = (s / 2 for s in size)
        v = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        me = bpy.data.meshes.new("b")
        me.from_pydata(v, [], f)
        me.materials.append(mat(col, rough))
        BOXES[key] = me
    o = link(bpy.data.objects.new("b", BOXES[key]), parent, loc)
    b = min(bev, min(size) * 0.35)
    if b > 0:
        m = o.modifiers.new("bev", "BEVEL")
        m.width, m.segments = b, 3
    return o

def ball(radius, col, parent=None, loc=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=24, ring_count=12)
    o = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat(col, 0.5))
    o.parent, o.location, o.scale = parent, loc, scale
    return o

def text(body, loc, size, col, width, rz=0.0):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = body, size, "CENTER", "CENTER"
    cu.materials.append(mat(col, 0.9, 0.25))
    o = link(bpy.data.objects.new("t", cu), None, loc)
    o.rotation_euler = (R(90), 0, rz)
    bpy.context.view_layer.update()
    if o.dimensions.x > width:
        o.scale = (width / o.dimensions.x,) * 3
    return o

def key(o, path, frame, value=None, index=-1):
    if value is not None:
        if index < 0:
            setattr(o, path, value)
        else:
            getattr(o, path)[index] = value
    o.keyframe_insert(path, index=index, frame=max(1, frame))

def show(o, visible, frame):
    for x in [o] + list(o.children_recursive):
        x.hide_render = not visible
        x.keyframe_insert("hide_render", frame=max(1, frame))

# ---------------------------------------------------------------- characters
SKINS = [(.36, .21, .13), (.46, .28, .17), (.58, .37, .23), (.72, .50, .34), (.86, .66, .50), (.29, .17, .11)]
SHIRTS = [(.86, .20, .33), (.12, .52, .80), (.13, .62, .45), (.55, .30, .75), (.93, .46, .10), (.20, .28, .60),
          (.78, .12, .12), (.10, .60, .65), (.95, .60, .70), (.45, .65, .20)]
HAIRS = [(.08, .05, .04), (.20, .11, .06), (.36, .20, .08), (.05, .04, .07), (.55, .30, .10)]
PANTS = [(.18, .20, .27), (.28, .22, .15), (.10, .14, .30), (.30, .30, .34), (.15, .25, .22)]
DARK, WHITE = (.07, .05, .05), (.96, .96, .96)

def person(shirt, pants, skin, hair, style, glasses=False, mike=False):
    p = {"root": empty()}
    p["body"] = empty(p["root"])                      # moves up and down (sit / stand / bounce)
    torso = p["torso"] = empty(p["body"], (0, 0, .80))
    box((1.0, .55, .92), shirt, torso, (0, 0, .46), .06)
    head = p["head"] = empty(torso, (0, 0, .93))
    box((.96, .84, .86), skin, head, (0, 0, .43), .07)
    fy = -.425
    p["eyes"] = []
    for x in (-.19, .19):
        e = box((.11, .03, .17), DARK, head, (x, fy, .47), .045)
        box((.035, .02, .035), WHITE, e, (.02, -.02, .045), .012)
        box((.18, .025, .035), hair, head, (x, fy, .63), .01)
        p["eyes"].append(e)
    m = p["mouth"] = {}
    smile = empty(head, (0, fy, .22))
    for i, x in enumerate((-.12, -.065, 0, .065, .12)):
        box((.07, .025, .04), DARK, smile, (x, 0, abs(i - 2) ** 2 * .012), .012)
    wide = empty(head, (0, fy, .21))
    box((.26, .025, .15), DARK, wide, bev=.06)
    box((.15, .02, .05), (.80, .30, .35), wide, (0, -.012, -.04), .02)
    box((.18, .02, .03), WHITE, wide, (0, -.012, .052), .008)
    half = empty(head, (0, fy, .21))
    box((.22, .025, .08), DARK, half, bev=.035)
    round_ = empty(head, (0, fy, .21))
    box((.13, .025, .13), DARK, round_, bev=.045)
    flat = empty(head, (0, fy, .22))
    box((.20, .025, .04), DARK, flat, bev=.012)
    m.update(smile=smile, wide=wide, half=half, round=round_, flat=flat)
    # hair: a cap with side pieces, then a style on top
    if style != "cap":
        box((1.02, .90, .24), hair, head, (0, .01, .85), .05)
        box((1.02, .26, .62), hair, head, (0, .34, .60), .05)
        for x in (-.50, .50):
            box((.07, .60, .34), hair, head, (x, .08, .66), .02)
        for x, w in ((-.30, .38), (.10, .34), (.38, .22)):
            box((w, .08, .14), hair, head, (x, fy - .005, .79), .02)
    if style == "spikes":
        for x, y in ((-.34, -.18), (-.12, .04), (.12, -.2), (.34, .0), (-.02, -.34), (.24, .26), (-.28, .24)):
            s = box((.17, .17, .26), hair, head, (x, y, 1.02), .07)
            s.rotation_euler = (y * -.8, x * .9, 0)
    elif style == "bun":
        ball(.22, hair, head, (0, .10, 1.10))
    elif style == "puffs":
        for x in (-.55, .55):
            ball(.24, hair, head, (x, .06, .90))
    elif style == "long":
        box((1.04, .20, .95), hair, head, (0, .42, .38), .08)
    elif style == "cap":
        c = rng.choice(SHIRTS)
        box((1.02, .90, .26), c, head, (0, 0, .88), .09)
        box((.62, .34, .06), c, head, (0, -.55, .79), .02)
        box((1.0, .5, .30), hair, head, (0, .22, .62), .04)
    if glasses:
        for x in (-.19, .19):
            for sx, sz, dx, dz in ((.27, .03, 0, .11), (.27, .03, 0, -.11), (.03, .22, -.12, 0), (.03, .22, .12, 0)):
                box((sx, .02, sz), DARK, head, (x + dx, fy - .03, .47 + dz), .006)
        box((.12, .02, .03), DARK, head, (0, fy - .03, .52), .006)
    for side, x in (("L", .70), ("R", -.70)):          # R is screen-left when facing the camera
        sh = p["arm" + side] = empty(torso, (x * .92, 0, .86))
        box((.38, .44, .52), shirt, sh, (x * .08, 0, -.20), .05)
        el = p["elbow" + side] = empty(sh, (x * .08, 0, -.46))
        box((.34, .40, .42), skin, el, (0, 0, -.19), .05)
        hip = p["hip" + side] = empty(p["body"], (x * .36, 0, .82))
        box((.46, .48, .44), pants, hip, (0, 0, -.19), .04)
        knee = p["knee" + side] = empty(hip, (0, 0, -.40))
        box((.45, .47, .38), pants, knee, (0, 0, -.18), .04)
        box((.48, .60, .16), (.10, .10, .11), knee, (0, -.06, -.34), .05)
    if mike:                                           # yellow hoodie details
        deep = (.93, .68, .02)
        for x in (-.13, .13):
            box((.04, .03, .36), WHITE, torso, (x, -.29, .62), .012)
            box((.07, .04, .07), WHITE, torso, (x, -.295, .43), .015)
        box((.62, .05, .27), deep, torso, (0, -.285, .19), .03)
        box((.025, .02, .80), deep, torso, (0, -.28, .46), .004)
        box((1.04, .30, .34), deep, torso, (0, .30, .80), .12)    # hood
    return p

def set_mouth(p, name, frame):
    for k, o in p["mouth"].items():
        show(o, k == name, frame)

def rot(o, x, y, z, frame):
    key(o, "rotation_euler", frame, (R(x), R(y), R(z)))

# ---------------------------------------------------------------- real assets (fetched at run time, never committed)
ASSETS = os.environ.get("ASSETS_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
FILES = {}
for base, _, names_ in os.walk(ASSETS):
    for n_ in names_:
        FILES.setdefault(n_.lower(), os.path.join(base, n_))
BB_OK = all(k in FILES for k in ("blockbuddy.glb", "face_eyes.png", "face_mouth.png"))

def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

def cut(me, z, keep_top):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    geo = bm.verts[:] + bm.edges[:] + bm.faces[:]
    r = bmesh.ops.bisect_plane(bm, geom=geo, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=keep_top, clear_outer=not keep_top)
    edges = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if edges:
        bmesh.ops.holes_fill(bm, edges=edges)
    bm.to_mesh(me)
    bm.free()

def moved(me, offset):
    me = me.copy()
    me.transform(__import__("mathutils").Matrix.Translation(-Vector(offset)))
    return me

def bounds(me):
    return [(min(v.co[i] for v in me.vertices), max(v.co[i] for v in me.vertices)) for i in range(3)]

TEMPLATE = None
def bb_template():
    """Split the rigid BlockBuddy into parts so the same animation code can move them (with elbows and knees)."""
    global TEMPLATE
    if TEMPLATE:
        return TEMPLATE
    import bmesh
    new = import_glb(FILES["blockbuddy.glb"])
    rig = next(o for o in new if o.type == "ARMATURE")
    rig.data.pose_position = "REST"
    bpy.context.view_layer.update()
    obj = {k: next(o for o in new if o.name.startswith("BlockBuddy_" + k)) for k in ("Body", "Eyes", "Mouth", "Hair")}
    piv = {b.name: rig.matrix_world @ b.head_local for b in rig.data.bones}
    world = {}
    for k, o in obj.items():
        me = o.data.copy()
        me.transform(o.matrix_world)
        world[k] = me
    groups = {g.index: g.name for g in obj["Body"].vertex_groups}
    dom = [groups[max(v.groups, key=lambda g: g.weight).group] if v.groups else "torso" for v in obj["Body"].data.vertices]
    parts = {}
    for name in set(dom):
        me = world["Body"].copy()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i, d in enumerate(dom) if d != name], context="VERTS")
        bm.to_mesh(me)
        bm.free()
        parts[name] = me
    slots = [sl.material.name.split(".")[0] for sl in obj["Body"].material_slots]
    hair_name = obj["Hair"].material_slots[0].material.name.split(".")[0]
    TEMPLATE = dict(parts=parts, eyes=world["Eyes"], mouth=world["Mouth"], hair=world["Hair"], piv=piv, slots=slots, hair_slot=hair_name)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    return TEMPLATE

def paint(o, names_, colours):
    for i, sl in enumerate(o.material_slots):
        col = colours.get(names_[i] if i < len(names_) else "", (.5, .5, .5))
        sl.link = "OBJECT"
        sl.material = mat(col)

FACE = {}
def face_mat(sheet, skin):
    if (sheet, skin) not in FACE:
        m = bpy.data.materials.new("face")
        m.use_nodes = True
        nt = m.node_tree
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image, t.interpolation = bpy.data.images.load(FILES[sheet]), "Linear"
        b = nt.nodes["Principled BSDF"]
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])          # sheet background is transparent
        b.inputs["Roughness"].default_value = .7
        FACE[(sheet, skin)] = m
    return FACE[(sheet, skin)]

def face_plane(me, skin, sheet, du, dv, parent, offset):
    me = moved(me, offset)
    for l in me.uv_layers.active.data:
        l.uv = (l.uv[0] + du, l.uv[1] + dv)
    me.materials.clear()
    me.materials.append(face_mat(sheet, skin))
    return link(bpy.data.objects.new("face", me), parent)

def bb_person(shirt, pants, skin, hair, style, glasses=False, mike=False):
    T = bb_template()
    piv = T["piv"]
    colours = {"BB_shirt": shirt, "BB_skin": skin, "BB_pants": pants, "BB_shoes": (.08, .08, .09), "BB_hair": hair}
    hip_z, neck = piv["leg.L"].z, piv["head"]
    p = {"root": empty()}
    p["body"] = empty(p["root"])
    torso = p["torso"] = empty(p["body"], (0, 0, hip_z))
    head = p["head"] = empty(torso, (0, 0, neck.z - hip_z))
    def part(name, parent, pivot, me=None):
        o = link(bpy.data.objects.new(name, moved(me or T["parts"][name], pivot)), parent)
        paint(o, T["slots"], colours)
        return o
    part("torso", torso, (0, 0, hip_z))
    if "head" in T["parts"]:
        part("head", head, (0, 0, neck.z))
    for side in "LR":
        a, l = piv["arm." + side], piv["leg." + side]
        for bone, upper, lower, top, low_parent in (("arm." + side, "arm", "elbow", a, None), ("leg." + side, "hip", "knee", l, None)):
            me = T["parts"][bone]
            z0 = bounds(me)[2][0]
            mid = (top.z + z0) / 2
            up_me, low_me = me.copy(), me.copy()
            cut(up_me, mid, True)
            cut(low_me, mid, False)
            if upper == "arm":
                joint = p["arm" + side] = empty(torso, (top.x, 0, top.z - hip_z))
            else:
                joint = p["hip" + side] = empty(p["body"], (top.x, 0, top.z))
            second = p[lower + side] = empty(joint, (0, 0, mid - top.z))
            part(bone, joint, (top.x, 0, top.z), up_me)
            part(bone, second, (top.x, 0, mid), low_me)
    hb = bounds(T["hair"])
    hair_o = link(bpy.data.objects.new("hair", moved(T["hair"], (0, 0, neck.z))), head)
    paint(hair_o, [T["hair_slot"]], {T["hair_slot"]: hair})
    deco = empty(head)
    deco.scale = ((hb[0][1] - hb[0][0]) / 1.0, (hb[1][1] - hb[1][0]) / .90, (hb[2][1] - neck.z) / .97)
    p["mouth"] = {k: empty(head) for k in ("smile", "wide", "half", "round", "flat")}
    for k, (du, dv) in {"smile": (0, 0), "wide": (.25, 0), "half": (.25, -.5), "round": (.5, 0), "flat": (0, -.5)}.items():
        face_plane(T["mouth"], skin, "face_mouth.png", du, dv, p["mouth"][k], (0, 0, neck.z))
    p["eyes"] = []
    p["blink"] = (face_plane(T["eyes"], skin, "face_eyes.png", 0, 0, head, (0, 0, neck.z)),
                  face_plane(T["eyes"], skin, "face_eyes.png", .25, 0, head, (0, 0, neck.z)))
    fy = -.45
    if style == "spikes":
        for x, y in ((-.34, -.18), (-.12, .04), (.12, -.2), (.34, .0), (-.02, -.34), (.24, .26), (-.28, .24)):
            sp = box((.17, .17, .26), hair, deco, (x, y, 1.0), .07)
            sp.rotation_euler = (y * -.8, x * .9, 0)
    elif style == "bun":
        ball(.22, hair, deco, (0, .10, 1.08))
    elif style == "puffs":
        for x in (-.55, .55):
            ball(.24, hair, deco, (x, .06, .88))
    elif style == "long":
        box((1.04, .20, .95), hair, deco, (0, .42, .38), .08)
    if glasses:
        for x in (-.19, .19):
            for sx, sz, dx, dz in ((.27, .03, 0, .11), (.27, .03, 0, -.11), (.03, .22, -.12, 0), (.03, .22, .12, 0)):
                box((sx, .02, sz), DARK, deco, (x + dx, fy, .47 + dz), .006)
    if mike:
        tb = bounds(T["parts"]["torso"])
        front, back, bottom, top = tb[1][0], tb[1][1], tb[2][0] - hip_z, tb[2][1] - hip_z
        h, deep = top - bottom, (.93, .68, .02)
        for x in (-.13, .13):
            box((.04, .03, h * .40), WHITE, torso, (x, front - .02, bottom + h * .70), .012)
            box((.07, .04, .07), WHITE, torso, (x, front - .025, bottom + h * .48), .015)
        box((.62, .05, h * .30), deep, torso, (0, front - .012, bottom + h * .22), .03)
        box((.025, .02, h * .88), deep, torso, (0, front - .008, bottom + h * .50), .004)
        box((1.0, .28, .32), deep, torso, (0, back + .04, top - .10), .12)
    return p

def prop(name, loc, height, rz=0.0):
    """Place a PocketPlaces model, resized to the given height, standing on the ground."""
    if name + ".glb" not in FILES:
        return
    new = import_glb(FILES[name + ".glb"])
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    if not pts:
        return
    lo = Vector([min(q[i] for q in pts) for i in range(3)])
    hi = Vector([max(q[i] for q in pts) for i in range(3)])
    k = height / max(hi.z - lo.z, .01)
    holder = empty()
    for o in new:
        if o.parent not in new:
            mw = o.matrix_world.copy()
            o.parent = holder
            o.matrix_world = mw
    spin = __import__("mathutils").Matrix.Rotation(rz, 4, "Z")
    holder.scale = (k,) * 3
    holder.rotation_euler.z = rz
    holder.location = Vector(loc) - spin @ (Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)) * k)

# ---------------------------------------------------------------- room themes
THEMES = {
    "classroom": dict(walls=[(.93, .84, .66), (.70, .82, .72), (.72, .80, .92), (.95, .78, .68)], floors=[(.60, .40, .24), (.70, .52, .34)], board=[(.10, .34, .24), (.12, .20, .34)]),
    "lab": dict(walls=[(.78, .88, .90), (.86, .86, .92)], floors=[(.55, .58, .62), (.40, .50, .55)], board=[(.95, .96, .97)]),
    "outdoor": dict(walls=[None], floors=[(.36, .62, .28), (.45, .66, .30)], board=[(.10, .34, .24)]),
}
if "red-apple-tree.glb" in FILES:
    THEMES["orchard"] = dict(walls=[None], floors=[(.42, .60, .24), (.52, .66, .30)], board=[(.10, .34, .24)])
if "gallery-bench.glb" in FILES:
    THEMES["gallery"] = dict(walls=[(.92, .86, .78), (.86, .78, .70)], floors=[(.55, .50, .46), (.62, .48, .36)], board=[(.12, .20, .34)])
theme_name = tl.get("environment") if tl.get("environment") in THEMES else rng.choice(list(THEMES))
TH = THEMES[theme_name]
wall, floor, boardc = rng.choice(TH["walls"]), rng.choice(TH["floors"]), rng.choice(TH["board"])
W2, Y0, Y1 = 5.2, -9.5, 3.6
for i in range(-6, 6):
    for j in range(-10, 4):
        shade = 1.0 if (i + j) % 2 else .91
        box((1.0, 1.0, .1), tuple(round(c * shade, 3) for c in floor), None, (i + .5, j + .5, -.05), 0)
if wall:
    low = tuple(round(c * .72, 3) for c in wall)
    for x, y, sx, sy in ((0, Y1 + .15, W2 * 2, .3), (-W2 - .15, (Y0 + Y1) / 2, .3, Y1 - Y0), (W2 + .15, (Y0 + Y1) / 2, .3, Y1 - Y0)):
        box((sx, sy, 9.0), wall, None, (x, y, 4.5), 0)
    box((W2 * 2, .06, .9), low, None, (0, Y1 - .02, .45), 0)
    side = rng.choice((-1, 1))
    for y in (1.2, -2.2, -5.6):                        # windows on one side
        box((.1, 2.1, 1.8), WHITE, None, (side * W2, y, 2.7), .02)
        o = box((.12, 1.9, 1.6), (.62, .82, .98), None, (side * (W2 - .02), y, 2.7), 0)
        box((.14, .07, 1.6), WHITE, None, (side * (W2 - .03), y, 2.7), 0)
    for i in range(rng.randint(2, 3)):                 # posters on the other side
        box((.08, 1.2, 1.5), rng.choice(SHIRTS), None, (-side * W2, 1.6 - i * 2.2, 2.7 + rng.uniform(-.25, .25)), .01)
else:
    for x in (-7.5, -4.8, 4.9, 7.8, -2.6, 2.9):
        y = 5.5 + rng.uniform(-.8, 1.5)
        box((.5, .5, 2.2), (.45, .28, .15), None, (x, y, 1.1), .1)
        for dz, r in ((2.6, 1.15), (3.5, .85)):
            ball(r, (.22, .55, .22), None, (x + rng.uniform(-.3, .3), y + .8, dz))
BX, BY = -.3, Y1 - .12
box((5.0, .12, 2.3), (.45, .27, .12), None, (BX, BY, 2.95), .04)
box((4.7, .1, 2.0), boardc, None, (BX, BY - .06, 2.95), .01)
ink = (.12, .16, .25) if boardc[0] > .5 else (.97, .97, .92)
if not wall:
    for x in (BX - 2.2, BX + 2.2):
        box((.18, .18, 2.0), (.45, .27, .12), None, (x, BY, .9), .02)
if theme_name == "orchard":
    for x in (-3.9, 4.3):
        prop("red-apple-tree", (x * 1.35, 5.4, 0), rng.uniform(3.6, 4.4), rng.uniform(0, 6))
    for x in (-7.0, 7.2):
        prop("trail-fir", (x, rng.uniform(5.0, 7.0), 0), rng.uniform(4.0, 5.0))
    prop("apple-crate", (-4.2, 1.2, 0), .7, rng.uniform(-.5, .5))
    prop("orchard-sign", (4.4, 1.4, 0), 1.5, -.3)
    prop("watering-can", (-3.5, 2.2, 0), .55, .6)
    prop("terracotta-pot-stack", (3.6, 2.8, 0), .9)
elif theme_name == "gallery":
    prop("gallery-bench", (-4.1, 2.2, 0), .8, 1.2)
    prop("tall-gallery-plinth", (-3.6, 3.0, 0), 1.4)
    prop("bronze-heron", (4.3, 2.6, 0), 2.0, -.5)
    prop("agave-pot", (3.5, 3.0, 0), 1.0)
    prop("departure-board", (-4.5, .2, 0), 2.2, 1.4)
decor = [] if theme_name in ("orchard", "gallery") else rng.sample(["shelf", "plant", "globe"], 2)
if "shelf" in decor:
    for z in (.3, 1.0, 1.7):
        box((1.4, .55, .1), (.55, .35, .18), None, (-3.9, 3.1, z), .02)
        x = -4.45
        while x < -3.35:
            w = rng.uniform(.1, .2)
            box((w, .4, rng.uniform(.35, .55)), rng.choice(SHIRTS), None, (x, 3.1, z + .3), .02)
            x += w + .02
if "plant" in decor:
    box((.55, .55, .6), (.75, .38, .22), None, (4.2, 2.7, .3), .1)
    for dx, dz, r in ((0, .95, .45), (-.25, .75, .3), (.28, .72, .3)):
        ball(r, (.16, .52, .25), None, (4.2 + dx, 2.7, dz))
if "globe" in decor:
    box((.8, .6, .9), (.55, .35, .18), None, (3.6, 2.9, .45), .03)
    ball(.36, (.18, .45, .85), None, (3.6, 2.9, 1.3))
    for d in ((-.14, -.3, .1), (.16, -.28, -.08), (.02, -.33, .2)):
        ball(.11, (.30, .65, .28), None, (3.6 + d[0], 2.9 + d[1], 1.3 + d[2]), (1, .5, .8))

# ---------------------------------------------------------------- class: seats, desks, students
make_person = bb_person if BB_OK else person
print("CHARACTERS", "BlockBuddy" if BB_OK else "built in code (BlockBuddy files not found)", flush=True)
names = tl["students"]
cols = 3 if len(names) != 8 else 4
spacing = 1.95 if cols == 3 else 1.6
speakers = [s["who"] for s in SEGS if s["who"] != "Mike"]
order = list(dict.fromkeys(speakers + names))           # speakers sit in the front rows
slots = []
for row in range((len(order) + cols - 1) // cols):
    n = min(cols, len(order) - row * cols)
    xs = [(i - (n - 1) / 2) * spacing for i in range(n)]
    rng.shuffle(xs)
    slots += [(x + rng.uniform(-.08, .08), -1.1 - row * 1.95) for x in xs]
styles = ["short", "bun", "puffs", "long", "cap", "spikes"]
skins = rng.sample(SKINS, len(SKINS))
shirts = rng.sample(SHIRTS, len(SHIRTS))
deskc = rng.choice([(.70, .46, .25), (.85, .66, .42), (.50, .60, .70)])
chairc = rng.choice([(.20, .38, .70), (.70, .20, .20), (.22, .55, .40), (.55, .34, .18)])
STU = {}
SCALE = .74
SIT = -.20
for i, (name, (x, y)) in enumerate(zip(order, slots)):
    p = make_person(shirts[i % len(shirts)], rng.choice(PANTS), skins[i % len(skins)], rng.choice(HAIRS),
               styles[(i + tl["seed"]) % len(styles)], glasses=rng.random() < .2)
    p["root"].location, p["root"].rotation_euler, p["root"].scale = (x, y, 0), (0, 0, math.pi), (SCALE,) * 3
    before_ = set(bpy.data.objects)
    # chair (behind the student, toward -y) and desk (toward the board)
    box((.82, .70, .10), chairc, None, (x, y - .02, .42), .03)
    box((.82, .10, .80), chairc, None, (x, y - .39, .90), .03)
    for dx in (-.33, .33):
        for dy in (-.33, .27):
            box((.08, .08, .40), (.25, .25, .27), None, (x + dx, y + dy, .20), .01)
    box((1.25, .62, .09), deskc, None, (x, y + .72, 1.02), .025)
    for dx in (-.55, .55):
        box((.09, .52, 1.0), deskc, None, (x + dx, y + .72, .50), .015)
    if rng.random() < .7:
        box((.36, .28, .06), rng.choice(SHIRTS), None, (x + rng.uniform(-.3, .3), y + .70, 1.10), .01)
    p["furniture"] = [o for o in bpy.data.objects if o not in before_]
    p["pos"] = Vector((x, y, 0))
    STU[name] = p

MIKE = make_person((1.0, .78, .06), (.13, .17, .36), (.62, .40, .26), (.06, .04, .03), "spikes", mike=True)
SPOTS = {"right": (2.2, 1.5), "center": (.2, 1.7), "left": (-2.3, 1.5)}
rope = None

# ---------------------------------------------------------------- base poses
def stand_pose(p, frame):
    key(p["body"], "location", frame, (0, 0, 0))
    for s in "LR":
        rot(p["hip" + s], 0, 0, 0, frame)
        rot(p["knee" + s], 0, 0, 0, frame)

def sit_pose(p, frame):
    key(p["body"], "location", frame, (0, 0, SIT))
    for s in "LR":
        rot(p["hip" + s], -88, 0, 0, frame)
        rot(p["knee" + s], 88, 0, 0, frame)

def arms(p, frame, l=(0, 6, 0, 0), r=(0, -6, 0, 0)):
    for s, v in (("L", l), ("R", r)):
        rot(p["arm" + s], v[0], v[1], v[2], frame)
        rot(p["elbow" + s], v[3], 0, 0, frame)

REST_SIT = dict(l=(-22, 5, 0, -55), r=(-22, -5, 0, -55))
for p in STU.values():
    sit_pose(p, 1)
    arms(p, 1, **REST_SIT)
    set_mouth(p, "smile", 1)
stand_pose(MIKE, 1)
arms(MIKE, 1)
set_mouth(MIKE, "smile", 1)
for p in [MIKE] + list(STU.values()):                  # blinking and small head life
    f = rng.randint(10, 60)
    if "blink" in p:
        key(p["blink"][1], "hide_render", 1, True)
        g = f
        while g < LAST:
            for eye, hidden in ((p["blink"][0], (True, False)), (p["blink"][1], (False, True))):
                key(eye, "hide_render", g - 2, hidden[1])
                key(eye, "hide_render", g, hidden[0])
                key(eye, "hide_render", g + 2, hidden[1])
            g += rng.randint(48, 110)
    while f < LAST:
        for e in p["eyes"]:
            key(e, "scale", f - 2, (1, 1, 1))
            key(e, "scale", f, (1, 1, .12))
            key(e, "scale", f + 2, (1, 1, 1))
        f += rng.randint(48, 110)
    f = 1
    while f < LAST:
        rot(p["head"], rng.uniform(-3, 3), rng.uniform(-3, 3), rng.uniform(-9, 9), f)
        f += rng.randint(20, 44)

VIS = {"X": "smile", "A": "flat", "B": "half", "C": "half", "D": "wide", "E": "round", "F": "round", "G": "flat", "H": "half"}
ball_o = ball(.19, (.85, .08, .05))
ball_o.hide_render = True
key(ball_o, "hide_render", 1)

mike_at = Vector((*SPOTS["right"], 0))
key(MIKE["root"], "location", 1, mike_at)
FACT = tl.get("fact", "").strip()
if FACT and not any(x["shot"] == "board" for x in SEGS):
    mikes = [x for x in SEGS[len(SEGS) // 2:] if x["who"] == "Mike" and x["action"] != "drop_ball"]
    if mikes:
        mikes[0]["shot"], mikes[0]["action"] = "board", "point_board"

def wrap(t, n=14):
    rows = [""]
    for w in t.split():
        if rows[-1] and len(rows[-1]) + 1 + len(w) > n:
            rows.append("")
        rows[-1] = (rows[-1] + " " + w).strip()
    return "\n".join(rows[:4])

board_texts = []
last_board = None
spans = []
for i, s in enumerate(SEGS):
    f0 = int(s["start"] * FPS) + 1
    f1 = f0 + int(s["dur"] * FPS)
    nxt = int(SEGS[i + 1]["start"] * FPS) if i + 1 < len(SEGS) else LAST
    spans.append((1 if i == 0 else f0 - 4, nxt - 5 if i + 1 < len(SEGS) else LAST))
    who, act = s["who"], s["action"]
    p = MIKE if who == "Mike" else STU.get(who, MIKE)
    for c in s["cues"]:
        set_mouth(p, VIS.get(c["value"], "smile"), f0 + round(c["start"] * FPS))
    set_mouth(p, "smile", f1)
    f = f0
    while f < f1 - 6:                                   # nod while talking
        rot(p["head"], -5, 0, rng.uniform(-6, 6), f)
        rot(p["head"], 4, rng.uniform(-4, 4), rng.uniform(-6, 6), f + 6)
        f += rng.randint(12, 20)
    write = s["board"].upper()
    if FACT and (s["shot"] == "board" or i >= len(SEGS) - 3):      # the fact: on board shots and through the ending
        write = wrap(FACT)
    if write and write != last_board:
        board_texts.append((spans[-1][0], write))
        last_board = write
    if p is MIKE:
        want = Vector((*SPOTS[s["walk"]], 0)) if s.get("walk") in SPOTS else mike_at
        if s["shot"] == "board":
            want = Vector((1.5, 1.5, 0))
        if i and (want - mike_at).length > .3:          # quick walk when the director asks
            start, end = f0 - 2, f0 + 14
            key(MIKE["root"], "location", start, mike_at)
            key(MIKE["root"], "location", end, want)
            for n in range(5):
                swing = 0 if n in (0, 4) else (30 if n % 2 else -30)
                rot(MIKE["hipL"], swing, 0, 0, start + n * 4)
                rot(MIKE["hipR"], -swing, 0, 0, start + n * 4)
            mike_at = want
        else:
            key(MIKE["root"], "location", f0, mike_at)
        rot(MIKE["root"], 0, 0, -14 if mike_at.x > 0 else 14, f0)
        arms(MIKE, f0 - 3)
        if act == "point_board":
            side = "R" if mike_at.x > 0 else "L"
            v = (-25, 105, 0, -5) if side == "R" else (-25, -105, 0, -5)
            arms(MIKE, f0 + 8, **{side.lower(): v})
            arms(MIKE, f1 - 6, **{side.lower(): v})
        elif act == "wave":
            for n, f in enumerate(range(f0 + 6, max(f0 + 30, f1 - 6), 7)):
                arms(MIKE, f, r=(0, 140 + (18 if n % 2 else -18), 0, -10))
        elif act == "think":
            arms(MIKE, f0 + 6, r=(-55, -35, 0, -120))
            arms(MIKE, f1 - 4, r=(-55, -35, 0, -120))
        elif act == "jump":
            arms(MIKE, f0 + 5, l=(0, -150, 0, -10), r=(0, 150, 0, -10))
            for n, f in enumerate(range(f0 + 2, f0 + 26, 4)):
                key(MIKE["body"], "location", f, (0, 0, .3 if n % 2 else 0))
            key(MIKE["body"], "location", f0 + 28, (0, 0, 0))
        elif act == "count":
            for n, f in enumerate(range(f0 + 6, f1 - 4, 14)):
                arms(MIKE, f, r=(-55, -15, 0, -80 - 20 * (n % 2)), l=(-45, 15, 0, -65))
        elif act == "drop_ball":
            arms(MIKE, f0 + 8, r=(-80, -28, 0, -8))
            arms(MIKE, f0 + 40, r=(-80, -28, 0, -8))
            sc.frame_set(f0 + 8)
            bpy.context.view_layer.update()
            hand = MIKE["elbowR"].matrix_world @ Vector((0, 0, -.55))
            key(ball_o, "hide_render", f0, False)
            ball_o.location = hand
            key(ball_o, "location", f0 + 8)
            drop = f0 + 8 + max(10, int(s["dur"] * FPS * .45))
            arms(MIKE, drop, r=(-80, -28, 0, -8))
            key(ball_o, "location", drop, hand)
            z, v, f, b = hand.z, 0.0, drop, 0
            while b < 4 and f < drop + 70:
                f += 1
                v -= 9.8 / FPS
                z += v / FPS
                if z < .19:
                    z, v, b = .19, -v * .55, b + 1
                key(ball_o, "location", f, (hand.x, hand.y, z))
        else:                                           # explain: lively, never the same twice
            f = f0 + 6
            while f < f1 - 6:
                arms(MIKE, f, r=(rng.uniform(-65, -20), rng.uniform(-35, -8), 0, rng.uniform(-90, -30)),
                     l=(rng.uniform(-50, 0), rng.uniform(8, 30), 0, rng.uniform(-70, -10)))
                f += rng.randint(16, 26)
        arms(MIKE, f1 + 6)
    else:
        standing = act in ("stand", "jump")
        if standing:
            for f, pose in ((f0 - 6, sit_pose), (f0 + 4, stand_pose), (f1 + 2, stand_pose), (f1 + 12, sit_pose)):
                pose(p, f)
        else:
            up = dict(l=REST_SIT["l"], r=(0, 165, 0, -5))
            arms(p, f0 - 8, **REST_SIT)
            arms(p, f0 + 2, **up)
            arms(p, min(f1, f0 + 30), **up)
            arms(p, f1 + 4, **REST_SIT)

end_at = int((SEGS[-1]["start"] + SEGS[-1]["dur"]) * FPS) + 2
for n_, f in enumerate(range(end_at, LAST + 1, 5)):
    arms(MIKE, f, r=(0, 140 + (20 if n_ % 2 else -20), 0, -10))
    for p in STU.values():
        arms(p, f, l=(0, -150 - (12 if n_ % 2 else 0), 0, -10), r=(0, 150 + (12 if n_ % 2 else 0), 0, -10))

for n, (f, body) in enumerate(board_texts):
    t = text(body, (BX, BY - .14, 3.0), .42 if body == wrap(FACT) and FACT else .85, ink, 2.8)
    end = board_texts[n + 1][0] if n + 1 < len(board_texts) else LAST + 1
    if n:
        show(t, False, 1)
    show(t, True, f)
    if end <= LAST:
        show(t, False, end)

# ---------------------------------------------------------------- camera: a different plan every video
cam_d = bpy.data.cameras.new("c")
cam_d.sensor_fit, cam_d.sensor_height = "VERTICAL", 24
cam = link(bpy.data.objects.new("c", cam_d))
sc.camera = cam

def body_parts(p):
    skip = set()
    for o in list(p["mouth"].values()):
        skip.update([o] + list(o.children_recursive))
    skip.update(p.get("blink", ()))
    return [o for o in p["root"].children_recursive if o.type == "MESH" and o not in skip], skip

def framing(s):
    """Camera position, aim, lens, and who it is looking at (None = the whole room)."""
    sc.frame_set(int(s["start"] * FPS) + 20)
    m = MIKE["root"].location.copy()
    shot = s["shot"]
    if s["action"] == "drop_ball":
        return m + Vector((-1.1, -7.4, 3.4)), m + Vector((-.7, 0, 1.25)), 40, "Mike"
    if shot == "student_close" and s["who"] in STU:
        p = STU[s["who"]]["pos"]
        z = 1.75 if s["action"] in ("stand", "jump") else 1.28
        return p + Vector((rng.choice((-.7, .7)), 4.3, z + .85)), p + Vector((0, 0, z - .05)), 58, s["who"]
    if shot == "class_faces":
        return Vector((rng.uniform(-1.2, 1.2), 3.25, 4.3)), Vector((0, -2.5, .9)), 27, "class"
    if shot == "wide_back":
        return Vector((rng.uniform(-1.2, 1.2), -9.6, 4.9)), Vector((m.x * .15, 1.0, 1.6)), 31, None
    if shot == "board":
        x = BX + .6
        return Vector((x, -5.8, 3.3)), Vector((x, 2.6, 2.3)), 29, "Mike"
    if shot == "mike_close":
        return m + Vector((rng.uniform(-.5, .5), -6.2, 2.6)), m + Vector((0, 0, 2.05)), 54, "Mike"
    return m + Vector((rng.uniform(-.9, .9), -6.6, 2.7)), m + Vector((0, 0, 1.62)), 56, "Mike"

def in_the_way(p, cam_pos, target):
    a_, b_, q = Vector((cam_pos.x, cam_pos.y)), Vector((target.x, target.y)), Vector((p["pos"].x, p["pos"].y))
    d = b_ - a_
    t = (q - a_).dot(d) / max(d.length_squared, .001)
    if t < -.15 or t > .93:
        return False
    return (q - (a_ + d * max(0, t))).length < 1.25

blockers = []
for s_, (a, b) in zip(SEGS, spans):
    pos, tgt, lens, subject = framing(s_)
    move = s_.get("move", "push_in")
    side = (tgt - pos).cross(Vector((0, 0, 1))).normalized()
    start, end = pos, pos
    if move == "push_in":
        end = pos.lerp(tgt, .11)
    elif move == "pull_out":
        start = pos.lerp(tgt, .11)
    elif move in ("pan_left", "pan_right"):
        shift = side * (.45 if move == "pan_right" else -.45)
        start, end = pos - shift, pos + shift
    for f, c in ((a, start), (b, end)):                 # eased by Blender between the two keys
        key(cam, "location", f, c)
        key(cam, "rotation_euler", f, (tgt - c).to_track_quat("-Z", "Y").to_euler())
        key(cam_d, "lens", f, lens)
    hide = set()
    if subject == "class":
        hide = {"Mike"}
    elif subject:
        hide = {n for n, p in STU.items() if n != subject and in_the_way(p, pos, tgt)}
        if subject != "Mike":
            hide.add("Mike")
    blockers.append((a, hide))
    if subject == "Mike":                               # turn to the lens
        rot(MIKE["root"], 0, 0, math.degrees(math.atan2(pos.x - tgt.x, tgt.y - pos.y)) * -1, a + 1)

everyone = dict(STU, Mike=MIKE)
for n, p in everyone.items():
    parts, _ = body_parts(p)
    parts += p.get("furniture", [])
    was = False
    for a, hide in blockers:
        now = n in hide
        if now != was or a <= 1:
            for o in parts:
                key(o, "hide_render", a, now)
            was = now
    for o in list(p["mouth"].values()) + list(p.get("blink", ())):
        was = False
        for a, hide in blockers:
            now = n in hide
            if now != was or a <= 1:
                if a > 1:
                    key(o, "scale", a - 1, (0, 0, 0) if was else (1, 1, 1))
                key(o, "scale", a, (0, 0, 0) if now else (1, 1, 1))
                was = now

# ---------------------------------------------------------------- light and render
warm = rng.choice([(1.0, .90, .76), (1.0, .96, .90), (1.0, .82, .66)])
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (.45, .66, 1.0, 1) if not wall else (.75, .80, .95, 1)
bg.inputs[1].default_value = .75 if not wall else .55

def area(loc, energy, size, col, aim):
    d = bpy.data.lights.new("a", "AREA")
    d.energy, d.size, d.color = energy, size, col
    o = link(bpy.data.objects.new("a", d), None, loc)
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

area((-3.5, -3.0, 5.2), 320, 2.5, warm, (0, -1, .8))
area((4.0, -6.0, 4.0), 150, 3.0, (.75, .83, 1.0), (0, -3, 1))
area((1.0, -.6, 5.2), 180, 2.0, warm, (.8, 1.6, 1.2))
area((-2.0, 1.8, 4.6), 90, 2.0, (1, 1, 1), (-1, -2, 1))   # lights student faces

sc.render.engine = "CYCLES"
c = sc.cycles
c.samples, c.use_denoising, c.denoiser, c.max_bounces = 10, True, "OPENIMAGEDENOISE", 3
c.use_adaptive_sampling, c.adaptive_threshold = True, .08
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 432, 768
sc.render.image_settings.file_format = "PNG"
sc.frame_start, sc.frame_end, sc.frame_step = 1, LAST, 2
print("THEME", theme_name, "students", len(STU), "frames", LAST // 2, flush=True)
if MODE != "all":
    for f in [int(x) for x in MODE.split(",")]:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(FRAMES, f"f_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(FRAMES, "f_")
    bpy.ops.render.render(animation=True)
print("DONE", flush=True)
sys.stdout.flush()
os._exit(0)
