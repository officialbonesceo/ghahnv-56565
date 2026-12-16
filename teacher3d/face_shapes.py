"""
Procedural facial shape keys for the uploaded Mixamo/Tripo teacher.

The Tripo mesh has no separate mouth, eyes or eyelids and no morph targets,
so every expression is built by moving vertices near anchor points that are
computed from the head bone and the 'headfront' bone. Run inside Blender.

Shape keys created:
  Jaw_Open, Mouth_Wide, Mouth_Pucker, Smile, Frown,
  Brow_Up, Brow_Down, Blink
"""
import bpy
from mathutils import Vector

FACE_SHAPES = [
    "Jaw_Open", "Mouth_Wide", "Mouth_Pucker", "Smile", "Frown",
    "Brow_Up", "Brow_Down", "Blink",
]


def find_rig(context=None):
    """Return (armature_object, mesh_object) for the character."""
    arm = next((o for o in bpy.data.objects if o.type == 'ARMATURE'), None)
    mesh = next((o for o in bpy.data.objects
                 if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)), None)
    if mesh is not None and arm is None:
        arm = mesh.modifiers and next(m.object for m in mesh.modifiers if m.type == 'ARMATURE')
    if arm is None or mesh is None:
        raise RuntimeError("Need one armature and one mesh parented to it")
    return arm, mesh


def face_frame(arm):
    """Head anchor and face axes in WORLD space."""
    head_local = arm.data.bones["mixamorig:Head"].head_local
    front_local = arm.data.bones["headfront"].head_local
    to_world = arm.matrix_world
    head = to_world @ head_local
    front = to_world @ front_local
    up = Vector((0, 0, 1))
    fwd = (front - head)
    fwd.z = 0.0
    fwd.normalize()
    right = up.cross(fwd).normalized()
    return head, up, fwd, right


def smoothstep_falloff(dist, radius):
    if dist >= radius:
        return 0.0
    t = 1.0 - dist / radius
    return t * t * (3 - 2 * t)


def make_shape(mesh, name, centers, displace):
    """
    centers: list of (world_center, radius)
    displace(co_world, center_world, weight, side) -> world displacement vector
    Positions are edited in object-local space, so convert once.
    """
    if mesh.data.shape_keys is None:
        mesh.shape_key_add(name="Basis", from_mix=False)
    if name in mesh.data.shape_keys.key_blocks:
        return
    sk = mesh.shape_key_add(name=name, from_mix=False)
    basis = mesh.data.shape_keys.key_blocks["Basis"].data
    inv = mesh.matrix_world.inverted()
    mw = mesh.matrix_world
    for i, v in enumerate(basis):
        co_world = mw @ v.co
        total = Vector((0, 0, 0))
        for center, radius in centers:
            w = smoothstep_falloff((co_world - center).length, radius)
            if w > 0:
                total += displace(co_world, center, w)
        sk.data[i].co = v.co + inv.to_3x3() @ total


def build_face_shapes(arm, mesh):
    head, up, fwd, right = face_frame(arm)

    mouth = head + up * -0.03 + fwd * 0.10
    mouth_L = mouth + right * 0.03
    mouth_R = mouth - right * 0.03
    lower_face = mouth + up * -0.03
    brow = head + up * 0.075 + fwd * 0.10
    eye_L = head + up * 0.04 + fwd * 0.10 + right * 0.035
    eye_R = head + up * 0.04 + fwd * 0.10 - right * 0.035

    def side_of(co, center):
        return 1.0 if (co - center).dot(right) >= 0 else -1.0

    # Jaw drops and pushes slightly back
    make_shape(mesh, "Jaw_Open", [(lower_face, 0.075)],
               lambda co, c, w: (up * -0.025 + fwd * -0.004) * w * 10)

    # Corners of the mouth spread outward
    make_shape(mesh, "Mouth_Wide", [(mouth_L, 0.035), (mouth_R, 0.035)],
               lambda co, c, w: right * side_of(co, mouth) * 0.012 * w * 10)

    # Lips pull inward toward the mouth centre
    make_shape(mesh, "Mouth_Pucker", [(mouth, 0.04)],
               lambda co, c, w: (c - co) * 0.35 * w * 10)

    # Smile: corners go up and out
    make_shape(mesh, "Smile", [(mouth_L, 0.035), (mouth_R, 0.035)],
               lambda co, c, w: (up * 0.008 + right * side_of(co, mouth) * 0.006) * w * 10)

    # Frown: corners go down
    make_shape(mesh, "Frown", [(mouth_L, 0.035), (mouth_R, 0.035)],
               lambda co, c, w: (up * -0.008) * w * 10)

    # Eyebrows
    make_shape(mesh, "Brow_Up", [(brow, 0.05)],
               lambda co, c, w: up * 0.008 * w * 10)
    make_shape(mesh, "Brow_Down", [(brow, 0.05)],
               lambda co, c, w: (up * -0.006 + (c - co).normalized() * 0.002) * w * 10)

    # Blink: lids pull toward each eye centre
    make_shape(mesh, "Blink", [(eye_L, 0.03), (eye_R, 0.03)],
               lambda co, c, w: (c - co) * 0.6 * w)


if __name__ == "__main__":
    arm, mesh = find_rig()
    build_face_shapes(arm, mesh)
    print("Face shape keys ready:", [k.name for k in mesh.data.shape_keys.key_blocks])
