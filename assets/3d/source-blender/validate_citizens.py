"""Validate committed game exports without Blender or third-party dependencies."""
import hashlib, json, math, pathlib, struct
ROOT=pathlib.Path(__file__).resolve().parents[1]
DATA=ROOT.parents[1]/'rig-preview'/'addons'/'sprite_rigs'/'data'
SOURCE=json.loads((DATA/'clips.json').read_text())['humans']['clips']
HIERARCHY=json.loads((DATA/'skeletons.json').read_text())['citizen']+[['tool','hand_r'],['offhand','hand_l'],['nock','tool']]
BONES={n for n,_ in HIERARCHY}
CLIPS=set(SOURCE)|{'work','interact','emote'}
COMP={5120:'b',5121:'B',5122:'h',5123:'H',5125:'I',5126:'f'}
WIDTH={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def read(path):
    raw=path.read_bytes(); magic,version,n=struct.unpack_from('<4sII',raw,0)
    assert (magic,version,n)==(b'glTF',2,len(raw)),path
    size,kind=struct.unpack_from('<I4s',raw,12);assert kind==b'JSON'
    g=json.loads(raw[20:20+size]);base=20+size
    n,kind=struct.unpack_from('<I4s',raw,base);assert kind==b'BIN\0' and base+8+n==len(raw)
    binary=raw[base+8:]
    def access(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];fmt='<'+COMP[a['componentType']]*WIDTH[a['type']]
        step=v.get('byteStride',struct.calcsize(fmt));start=v.get('byteOffset',0)+a.get('byteOffset',0)
        assert start+(a['count']-1)*step+struct.calcsize(fmt)<=len(binary)
        return list(struct.iter_unpack(fmt,binary[start:start+a['count']*step])) if step==struct.calcsize(fmt) else [struct.unpack_from(fmt,binary,start+j*step) for j in range(a['count'])]
    return g,access,raw
def validate():
    manifest=json.loads((ROOT/'citizens'/'manifest.json').read_text())
    models=manifest['models'];assert len(models)==len(manifest['role_presets'])+6+len(manifest['palette_presets'])+len(manifest['facial_presets'])
    assert {p.stem for p in (ROOT/'exports-glb').glob('*.glb')}=={m['name'] for m in models}
    hashes={}
    for item in models:
        name=item['name'];p=ROOT/'exports-glb'/f'{name}.glb';g,access,raw=read(p)
        assert len(raw)==item['bytes'] and len(g['skins'])==1
        joints=g['skins'][0]['joints']; assert {g['nodes'][j]['name'] for j in joints}==BONES
        assert len(joints)==item['joints']==len(BONES)==43
        node_names={i:n['name'] for i,n in enumerate(g['nodes'])}
        parents={node_names[c]:n['name'] for n in g['nodes'] for c in n.get('children',[])}
        assert all(parents.get(n)==p for n,p in HIERARCHY if p),(name,'rig parenting')
        assert {a['name'] for a in g['animations']}==CLIPS
        assert {n['name'] for n in g['nodes'] if 'skin' in n}==set(item['modules'])
        tri=0
        for mesh in g['meshes']:
            for prim in mesh['primitives']:
                attrs=prim['attributes']; assert {'POSITION','NORMAL','COLOR_0','JOINTS_0','WEIGHTS_0'}<=set(attrs)
                pos=access(attrs['POSITION']);weights=access(attrs['WEIGHTS_0']);ind=access(prim['indices'])
                assert all(all(math.isfinite(x) for x in v) for v in pos)
                assert all(abs(sum(w)-1)<1e-5 for w in weights)
                assert all(all(0<=j<len(joints) for j in v) for v in access(attrs['JOINTS_0']))
                assert all(0<=v[0]<len(pos) for v in ind);assert len(ind)%3==0;tri+=len(ind)//3
        assert tri==item['triangles'] and 0<tri<=8000,(name,tri,item['triangles'])
        animations={a['name']:a for a in g['animations']}
        aliases={'interact':'talk','emote':'cheer','work':manifest['work_aliases'].get(item['spec'].get('role','peasant'),'hoe')}
        for alias,src in aliases.items():
            assert animations[alias]['samplers']==animations[src]['samplers'] and animations[alias]['channels']==animations[src]['channels'],(name,alias)
        for a in g['animations']:
            moving=False;duration=0
            for s in a['samplers']:
                ts=access(s['input']);vs=access(s['output'])
                assert len(ts)==len(vs) and all(t[0]>=0 for t in ts)
                duration=max(duration,ts[-1][0])
                assert all(t[0]<u[0] for t,u in zip(ts,ts[1:]))
                assert all(all(math.isfinite(x) for x in v) for v in vs)
                if len(vs)>1 and any(any(abs(x-y)>1e-4 for x,y in zip(v,vs[0])) for v in vs[1:]):moving=True
            assert moving,(name,a['name'],'no animated movement')
            source=aliases.get(a['name'],a['name']);assert abs(duration-SOURCE[source]['dur'])<.09,(name,a['name'],duration,SOURCE[source]['dur'])
        digest=hashlib.sha256(raw).hexdigest();assert digest not in hashes.values(),name
        hashes[name]=digest
    print(f'Validated {len(models)} GLBs, {len(models)*len(CLIPS)} moving animation clips, {sum(x["triangles"] for x in models):,} triangles, all skin weights, indices, source rig hierarchy, clip durations and aliases.')
    return hashes
if __name__=='__main__':validate()
