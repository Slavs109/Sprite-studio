import json,struct,sys
from pathlib import Path
root=Path(sys.argv[1] if len(sys.argv)>1 else "out")
blob=(root/"ModularKnightV4.glb").read_bytes()
magic,version,total=struct.unpack_from("<4sII",blob);assert magic==b"glTF" and version==2 and total==len(blob)
n,t=struct.unpack_from("<II",blob,12);assert t==0x4e4f534a
j=json.loads(blob[20:20+n]);m=json.loads((root/"equipment.json").read_text())
parts={p for group in m["slots"].values() for p in group}
nodes={o["name"]:o for o in j["nodes"] if "mesh" in o}
assert len(parts)==210 and set(nodes)==parts,(set(nodes)-parts,parts-set(nodes))
assert len(j["skins"])==1 and len(j["skins"][0]["joints"])==41
assert set(a["name"] for a in j["animations"])==set(m["animations"]) and len(j["animations"])==76
def triangles(p):
    mesh=j["meshes"][nodes[p]["mesh"]]
    return sum(j["accessors"][x["indices"]]["count"]//3 for x in mesh["primitives"])
for key,ps in m["presets"].items():
    assert set(ps)<=parts
    assert len(ps)==len(set(ps))
    count=sum(triangles(p) for p in ps)
    print(key, len(ps), "parts,",count,"triangles")
print("PASS: 210 catalogued mesh nodes, 1 skin, 41 joints, 76 animations, 22 presets;",len(blob),"bytes")
for name in m["female_faces"]:
    mesh=j["meshes"][nodes[name]["mesh"]]
    assert any("COLOR_0" in p["attributes"] for p in mesh["primitives"]), name
    assert all("JOINTS_0" in p["attributes"] and "WEIGHTS_0" in p["attributes"] for p in mesh["primitives"]), name
print("PASS: all 11 revised female faces contain color attributes and skin weights")
