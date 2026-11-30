# Head vertex-group mouth helpers (injected into teach script)
def head_vertex_indices(body):
    me = body.data
    vg = None
    for name in ("mixamorig:Head", "Head", "mixamorig_Head", "head"):
        vg = body.vertex_groups.get(name)
        if vg is not None:
            print("HEAD_VG", name)
            break
    idxs = []
    if vg is not None:
        for i in range(len(me.vertices)):
            try:
                if vg.weight(i) > 0.30:
                    idxs.append(i)
            except RuntimeError:
                pass
    if len(idxs) < 25:
        ranked = sorted(((v.co.z, i) for i, v in enumerate(me.vertices)), reverse=True)
        n = max(40, len(me.vertices) // 6)
        idxs = [i for _, i in ranked[:n]]
        print("HEAD_VG_FALLBACK topZ", len(idxs))
    else:
        print("HEAD_VG_COUNT", len(idxs))
    return idxs

def ensure_mouth_shape_key(body, arm=None):
    """Lower-front of HEAD verts only. Small open. Never chest/forehead."""
    from mathutils import Vector
    me = body.data
    if me.shape_keys is None:
        body.shape_key_add(name="Basis", from_mix=False)
    for kb in list(me.shape_keys.key_blocks):
        if kb.name.lower() in ("mouth_open", "mouth", "jaw_open"):
            try:
                body.shape_key_remove(key=kb)
            except Exception:
                pass
    head_idxs = head_vertex_indices(body)
    if not head_idxs:
        kb = body.shape_key_add(name="mouth_open", from_mix=False)
        kb.value = 0.0
        print("SHAPEKEY_NO_HEAD")
        return kb
    xs = [me.vertices[i].co.x for i in head_idxs]
    ys = [me.vertices[i].co.y for i in head_idxs]
    zs = [me.vertices[i].co.z for i in head_idxs]
    mn = Vector((min(xs), min(ys), min(zs)))
    mx = Vector((max(xs), max(ys), max(zs)))
    size = mx - mn
    h = max(size.z, 1e-6)
    cx = (mn.x + mx.x) * 0.5
    mouth_z0 = mn.z + h * 0.08
    mouth_z1 = mn.z + h * 0.42
    mouth_x_half = max(size.x * 0.28, 1e-4)
    y_front_thresh = mn.y + size.y * 0.55
    lower_down = h * 0.045
    upper_up = h * 0.012
    fwd = h * 0.015
    kb = body.shape_key_add(name="mouth_open", from_mix=False)
    moved = 0
    for i in head_idxs:
        v = me.vertices[i]
        if not (mouth_z0 <= v.co.z <= mouth_z1):
            continue
        dx = abs(v.co.x - cx)
        if dx > mouth_x_half:
            continue
        if v.co.y > y_front_thresh:
            continue
        tz = (v.co.z - mouth_z0) / max(1e-6, mouth_z1 - mouth_z0)
        w = max(0.0, 1.0 - dx / mouth_x_half) ** 1.5
        if w < 0.06:
            continue
        if tz < 0.55:
            lip = w * max(0.0, 1.0 - abs(tz - 0.30) * 1.3)
            kb.data[i].co.z -= lower_down * lip
            kb.data[i].co.y -= fwd * lip * 0.5
            moved += 1
        else:
            lip = w * max(0.0, 1.0 - abs(tz - 0.72) * 2.0)
            if lip < 0.08:
                continue
            kb.data[i].co.z += upper_up * lip
            moved += 1
    print("SHAPEKEY_MOUTH_MOVED", moved, "of head", len(head_idxs))
    if moved < 8:
        for i in head_idxs:
            v = me.vertices[i]
            if v.co.z < mn.z + h * 0.05 or v.co.z > mn.z + h * 0.50:
                continue
            if abs(v.co.x - cx) > mouth_x_half * 1.3:
                continue
            kb.data[i].co.z -= lower_down * 0.4
            moved += 1
        print("SHAPEKEY_FALLBACK", moved)
    kb.value = 0.0
    return kb
