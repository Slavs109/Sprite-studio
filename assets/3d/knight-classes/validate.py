"""Check every class GLB against the V4 source rig. python validate.py [DIR]"""
import gzip,hashlib,json,math,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;DIR=Path(sys.argv[1]) if len(sys.argv)>1 else HERE
CLASSES=[c+g for c in('Samurai','Necromancer','Dragoon','Corsair','Plague_Doctor','Archer') for g in('','_F')]
def load(b):
    assert b[:4]==b'glTF' and struct.unpack('<I',b[8:12])[0]==len(b)
    n=struct.unpack('<I',b[12:16])[0];return json.loads(b[20:20+n]),b[28+n:]
def read(j,b,i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    f={5121:'B',5123:'H',5125:'I',5126:'f'}[a['componentType']];w=struct.calcsize(f)*k;st=v.get('byteStride',w);o=v.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from('<'+f*k,b,o+x*st) for x in range(a['count'])]
src,sb=load(gzip.open(HERE/'../modular-knight/v4/ModularKnightV4.glb.gz').read())
def joints(j):return {j['nodes'][i]['name'] for i in j['skins'][0]['joints']}
def length(j,a):return max(j['accessors'][s['input']]['max'][0] for s in a['samplers'])
want={a['name']:length(src,a) for a in src['animations']};rows=[]
for c in CLASSES:
    raw=(DIR/(c+'.glb')).read_bytes();j,b=load(raw)
    assert len(j['skins'])==1 and joints(j)==joints(src),(c,'joints')
    got={a['name']:length(j,a) for a in j['animations']}
    assert set(got)==set(want),(c,'clips',set(got)^set(want))
    off=[k for k in want if abs(got[k]-want[k])>.05];assert not off,(c,'clip length',off)
    tris=0
    for n in j['nodes']:
        if 'mesh' not in n:continue
        for p in j['meshes'][n['mesh']]['primitives']:
            tris+=j['accessors'][p['indices']]['count']//3
            assert all(math.isfinite(x) for v in read(j,b,p['attributes']['POSITION']) for x in v),(c,n['name'],'positions')
            if 'skin' in n:
                assert all(abs(sum(w)-1)<.02 for w in read(j,b,p['attributes']['WEIGHTS_0'])),(c,n['name'],'weights')
    assert all('uri' not in i for i in j.get('images',[])) and b'Users' not in raw,(c,'external path')
    rows.append({'id':c,'file':c+'.glb','bytes':len(raw),'triangles':tris,'joints':len(joints(j)),'clips':len(got),'sha256':hashlib.sha256(raw).hexdigest()})
    print('PASS',c,tris,'triangles',len(got),'clips')
    raw=(DIR/(c+'-lod1.glb')).read_bytes();j,b=load(raw);assert joints(j)==joints(src) and b'Users' not in raw,(c,'lod1')
    n=sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives']);assert n<tris*.6,(c,'lod1 size')
    rows.append({'id':c+'-lod1','file':c+'-lod1.glb','bytes':len(raw),'triangles':n,'joints':len(joints(j)),'clips':0,'sha256':hashlib.sha256(raw).hexdigest()})
(DIR/'manifest.json').write_text(json.dumps({'source':'../modular-knight/v4 (KayKit Adventurers 1.0, CC0)','classes':rows},indent=2)+'\n',newline='\n')
(DIR/'SHA256SUMS').write_text(''.join(f"{hashlib.sha256((DIR/f).read_bytes()).hexdigest()}  {f}\n" for f in [r['file'] for r in rows]+['KnightClasses.blend']),newline='\n')
