"""Dependency-free structural validation of the shipped witch GLBs. python3 validate.py [--write]"""
import array, hashlib, json, math, pathlib, struct, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
FMT = {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}; N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def load(p):
    b = p.read_bytes(); assert b[:4] == b'glTF' and struct.unpack('<I', b[8:12])[0] == len(b), p.name; n = struct.unpack('<I', b[12:16])[0]; d = json.loads(b[20:20 + n]); body = b[28 + n:]
    def acc(i): a = d['accessors'][i]; v = d['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); k = N[a['type']] * a['count']; x = array.array(FMT[a['componentType']]); x.frombytes(body[o:o + k * x.itemsize]); return x
    return d, acc
def winding(pos, idx):
    """Closed components must enclose positive volume; catches inside-out parts that Blender's viewport hides."""
    key, ids = {}, []
    for i in range(0, len(pos), 3): ids.append(key.setdefault((round(pos[i], 5), round(pos[i + 1], 5), round(pos[i + 2], 5)), len(key)))
    par = list(range(len(key)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    edges = {}
    for t in range(0, len(idx), 3):
        a, b, c = (ids[idx[t + q]] for q in range(3)); par[find(a)] = find(b); par[find(b)] = find(c)
        for e in ((a, b), (b, c), (c, a)): k = (min(e), max(e)); edges[k] = edges.get(k, 0) + 1
    vol, opened = {}, {find(k[0]) for k, n in edges.items() if n == 1}
    for t in range(0, len(idx), 3):
        p, q, r = (pos[idx[t + s] * 3:idx[t + s] * 3 + 3] for s in range(3)); f = find(ids[idx[t]]); vol[f] = vol.get(f, 0) + p[0] * (q[1] * r[2] - q[2] * r[1]) - p[1] * (q[0] * r[2] - q[2] * r[0]) + p[2] * (q[0] * r[1] - q[1] * r[0])
    return sum(1 for f, v in vol.items() if f not in opened and v < -1e-9)
def check(p, man):
    d, acc = load(p); names = [n.get('name') for n in d['nodes']]; joints = [names[i] for i in d['skins'][0]['joints']]; assert joints == man['joints'], p.name + ' joints'; tris = verts = inside = 0
    for m in d['meshes']:
        for pr in m['primitives']:
            a = pr['attributes']; assert {'POSITION', 'NORMAL', 'TEXCOORD_0', 'COLOR_0', 'JOINTS_0', 'WEIGHTS_0'} <= set(a), m['name']; pos, nor, w, j, idx = acc(a['POSITION']), acc(a['NORMAL']), acc(a['WEIGHTS_0']), acc(a['JOINTS_0']), acc(pr['indices']); nv = len(pos) // 3; assert max(idx) < nv and max(j) < len(joints) and all(map(math.isfinite, pos)), m['name']; tris += len(idx) // 3; verts += nv
            for i in range(nv): assert abs(sum(w[4 * i:4 * i + 4]) - 1) < 1e-3, m['name'] + ' weights'; assert .5 < sum(x * x for x in nor[3 * i:3 * i + 3]) < 1.5, m['name'] + ' normals'
            if 'LOD' not in p.name: inside += winding(pos, idx)
        if m['name'] == 'Head_Witch': assert m['extras']['targetNames'] == man['expressions'], 'expressions'
    assert inside == 0, f'{p.name}: {inside} inside-out parts'; clips = {c['name'].replace('-loop', '') for c in d.get('animations', [])}
    for c in d.get('animations', []):
        for s in c['samplers']: t = acc(s['input']); assert all(b > a for a, b in zip(t, t[1:])) or len(t) == 1, c['name']; assert all(map(math.isfinite, acc(s['output']))), c['name']
    for im in d.get('images', []):
        if 'uri' in im: assert (p.parent / im['uri']).is_file(), im['uri']
    return {'triangles': tris, 'vertices': verts, 'clips': len(clips), 'materials': len(d['materials']), 'bytes': p.stat().st_size}, clips
def validate():
    man = json.loads((ROOT / 'witch.json').read_text()); rep = {}
    for p in sorted(ROOT.glob('*.glb')) + sorted((ROOT / 'modules').glob('*.glb')):
        rep[p.relative_to(ROOT).as_posix()], clips = check(p, man)
        if p.name.startswith('Witch') and 'Citizen' not in p.name: assert clips == set(man['clips']), p.name + ' clips'
        if 'Citizen' in p.name: assert clips == set(man['citizen_clips']), p.name
    parts = [x for v in man['slots'].values() for x in v]; assert len(parts) == len(set(parts)) and all((ROOT / 'modules' / f'{x}.glb').is_file() for x in parts); assert all(x in parts for v in man['presets'].values() for x in v)
    cit = json.loads((ROOT.parent / 'rigs' / 'citizen_rig.json').read_text()); assert {j['name'] for j in cit['joints']} <= set(man['joints']), 'citizen joint names preserved'; return rep
if __name__ == '__main__':
    r = validate(); print(json.dumps(r, indent=1)); print('OK', len(r), 'files')
    if '--write' in sys.argv:
        o = ROOT / 'validation'; o.mkdir(exist_ok=True); (o / 'structure.json').write_text(json.dumps(r, indent=1) + '\n'); fs = sorted(p for p in ROOT.rglob('*') if p.is_file() and p.suffix in ('.glb', '.blend', '.png', '.json') and 'validation' not in p.parts); (o / 'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}\n' for p in fs))
