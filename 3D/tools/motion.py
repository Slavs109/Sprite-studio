"""Turns clips into per-bone keys (with secondary motion) and writes them into GLB files."""
import json, math, struct
import numpy as np
from mathutils import Vector, Quaternion
import anim
from anim import FPS, Q, solve
from rig import BONES

SECONDARY = ("hair_back", "hat", "cape_01", "cape_02", "skirt_front", "skirt_back")
NAMES = list(BONES)
rest_basis = {}     # bone -> rest rotation in armature space, set from the Blender rig

def set_rest(rig):
    for b in rig.data.bones: rest_basis[b.name] = b.matrix_local.to_quaternion()

def _angle(D, P, a, b):
    """Forward swing of a limb, relative to the pelvis, degrees."""
    v = D["pelvis"].inverted() @ (P[b]-P[a])
    return math.degrees(math.atan2(-v.y, -v.z))

def sample_clip(name):
    c = anim.CLIPS[name]
    n = c["frames"]; loop = c["loop"]
    frames = [solve(c["fn"]((f % n)/n if loop else f/n)) for f in range(n+1)]
    # damped springs on the secondary bones, warmed up over extra cycles for loops
    state = {k: [0.0, 0.0] for k in SECONDARY}
    out = [None]*(n+1)
    order = [f % n for f in range(3*n)] + [0] if loop else list(range(n+1))
    prev_z = frames[0][1]["upper_chest"].z; prev_v = 0.0
    start = len(order)-(n+1) if loop else 0
    for i, f in enumerate(order):
        D, P = frames[f]
        z = P["upper_chest"].z; v = (z-prev_z)*FPS; acc = (v-prev_v)*FPS; prev_z, prev_v = z, v
        fwd = D["upper_chest"] @ Vector((0, -1, 0))
        lean = math.degrees(math.asin(max(-1, min(1, -fwd.z))))
        head_up = D["head"] @ Vector((0, 0, 1))
        flare = min(40, c["speed"]*30)
        hang = -.6*min(35, max(0, lean))
        legs = [_angle(D, P, f"thigh.{s}", f"shin.{s}") for s in "LR"]
        target = {
            "cape_01": flare*.8 + hang*.5 + max(-6, min(14, -acc*1.1)),
            "cape_02": flare*.55 + hang*.3 + max(-8, min(16, -acc*1.3)),
            "hair_back": flare*.28 + max(-5, min(10, -acc*.7)) + (-.4*max(0, lean) if abs(lean) < 45 else 0),
            "hat": max(-3, min(3, -acc*.22)),
            "skirt_front": -max(0, max(legs))*.78,
            "skirt_back": max(0, -min(legs))*.85 + flare*.25,
        }
        for k in SECONDARY:
            x, vx = state[k]
            stiff, damp = (400, 34) if k.startswith("skirt") else (110, 11)
            for _ in range(4):
                vx += (stiff*(target[k]-x) - damp*vx)/(FPS*4); x += vx/(FPS*4)
            state[k] = [x, vx]
        if i >= start:
            D = dict(D)
            for k in ("cape_01", "cape_02", "hair_back", "hat", "skirt_front", "skirt_back"):
                D[k] = D[BONES[k][1]] @ Q(state[k][0])
            out[i-start] = (D, P)
    if loop: out[n] = out[0]
    return out

_cache = {}
def bone_keys(name):
    """{bone: array (frames, 4) of basis quaternions w,x,y,z} and arrays of pelvis/root offsets."""
    if name in _cache: return _cache[name]
    frames = sample_clip(name)
    quats = {b: np.zeros((len(frames), 4), np.float32) for b in NAMES}
    loc = {"root": np.zeros((len(frames), 3), np.float32), "pelvis": np.zeros((len(frames), 3), np.float32)}
    last = {}
    for i, (D, P) in enumerate(frames):
        for b in NAMES:
            parent = BONES[b][1]
            rel = (D[parent].inverted() @ D[b]) if parent else D[b]
            q = rest_basis[b].conjugated() @ rel @ rest_basis[b]
            if b in last: q.make_compatible(last[b])
            elif q.w < 0: q.negate()
            last[b] = q; quats[b][i] = q[:]
        loc["root"][i] = (rest_basis["root"].conjugated() @ (P["root"]-BONES["root"][0]))[:]
        off = D["root"].inverted() @ (P["pelvis"]-P["root"]) - (BONES["pelvis"][0]-BONES["root"][0])
        loc["pelvis"][i] = (rest_basis["pelvis"].conjugated() @ off)[:]
    _cache[name] = (quats, loc)
    return _cache[name]

def blender_action(rig, name):
    import bpy
    quats, loc = bone_keys(name)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    slot = act.slots.new(id_type="OBJECT", name=rig.name)
    strip = act.layers.new("base").strips.new(type="KEYFRAME")
    bag = strip.channelbag(slot, ensure=True)
    def curve(path, index, values, group):
        fc = bag.fcurves.new(path, index=index)
        n = len(values); fc.keyframe_points.add(n)
        co = np.empty(n*2, np.float32); co[0::2] = np.arange(n); co[1::2] = values
        fc.keyframe_points.foreach_set("co", co); fc.update()
    for b in NAMES:
        v = quats[b]
        if np.ptp(v, axis=0).max() < 1e-5 and abs(v[0, 0]-1) < 1e-4: continue
        for k in range(4): curve(f'pose.bones["{b}"].rotation_quaternion', k, v[:, k], b)
    for b, v in loc.items():
        for k in range(3): curve(f'pose.bones["{b}"].location', k, v[:, k], b)
    return act

def add_animations(path, clip_names):
    """Appends clips to a GLB that already holds the skeleton. Constant tracks use two keys."""
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    g = json.loads(data[20:20+size]); rest = data[20+size:]
    binary = bytearray(rest[8:8+struct.unpack_from("<I", rest, 0)[0]] if rest else b"")
    nodes = {g["nodes"][j].get("name"): j for s in g["skins"] for j in s["joints"]}
    cache = {}
    def accessor(array, kind, minmax=False):
        key = (kind, array.tobytes())
        if key in cache: return cache[key]
        while len(binary) % 4: binary.append(0)
        g["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": array.nbytes})
        binary.extend(array.tobytes())
        acc = {"bufferView": len(g["bufferViews"])-1, "componentType": 5126, "count": len(array), "type": kind}
        if minmax: acc["min"] = [float(array.min())]; acc["max"] = [float(array.max())]
        g["accessors"].append(acc); cache[key] = len(g["accessors"])-1
        return cache[key]
    g["animations"] = []
    for name in clip_names:
        quats, loc = bone_keys(name)
        n = len(quats["root"])
        times = (np.arange(n, dtype=np.float32)/FPS)
        ends = times[[0, -1]]
        samplers, channels = [], []
        def add(node, path_, values, kind):
            constant = np.ptp(values, axis=0).max() < 1e-5
            v = values[[0, -1]] if constant else values
            samplers.append({"input": accessor(ends if constant else times, "SCALAR", True),
                             "output": accessor(np.ascontiguousarray(v, np.float32), kind), "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers)-1, "target": {"node": node, "path": path_}})
        for b in NAMES:
            node = g["nodes"][nodes[b]]
            r = node.get("rotation", [0, 0, 0, 1]); base = Quaternion((r[3], r[0], r[1], r[2]))
            w = np.array(base[:], np.float64)
            q = quats[b].astype(np.float64)
            a0, a1, a2, a3 = w
            b0, b1, b2, b3 = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
            prod = np.stack([a0*b1 + a1*b0 + a2*b3 - a3*b2,      # x
                             a0*b2 - a1*b3 + a2*b0 + a3*b1,      # y
                             a0*b3 + a1*b2 - a2*b1 + a3*b0,      # z
                             a0*b0 - a1*b1 - a2*b2 - a3*b3], 1)  # w
            add(nodes[b], "rotation", prod.astype(np.float32), "VEC4")
            if b in loc:
                t = Vector(node.get("translation", [0, 0, 0]))
                values = np.array([(t + base @ Vector(v.tolist()))[:] for v in loc[b]], np.float32)
                add(nodes[b], "translation", values, "VEC3")
        g["animations"].append({"name": name, "samplers": samplers, "channels": channels})
    while len(binary) % 4: binary.append(0)
    g["buffers"] = [{"byteLength": len(binary)}]
    j = json.dumps(g, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28+len(j)+len(binary)) + struct.pack("<I4s", len(j), b"JSON") + j
                     + struct.pack("<I4s", len(binary), b"BIN\0") + bytes(binary))
