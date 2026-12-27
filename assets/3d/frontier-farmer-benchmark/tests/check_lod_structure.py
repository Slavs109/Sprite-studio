import json,struct
from pathlib import Path
p=Path(__file__).resolve().parents[1]
def counts(f):
 b=f.read_bytes();n=struct.unpack_from("<I",b,12)[0];d=json.loads(b[20:20+n])
 return {m["name"]:sum(d["accessors"][s["indices"]]["count"]//3 for s in m["primitives"]) for m in d["meshes"]}
for label,limit in [("close",16000),("standard",5000)]:
 m=counts(p/f"farmer-apose-benchmark-{label}.glb")
 assert sum(m.values())<=limit,(label,sum(m.values()))
 assert m["Freestanding farming pitchfork shaft"]==24
 assert sorted(v for k,v in m.items() if k.startswith("Separate curved pitchfork tine"))==[36,36,36]
 assert not any(k.startswith(("Separate stitched knee patch","Knee patch sewn edge","Separate fitted waist belt")) for k in m)
 if label=="close":
  assert sorted(v for k,v in m.items() if k.startswith("Separate fitted leather vest panel"))==[756,756]
 else:assert not any(k.startswith("Separate fitted leather vest panel") for k in m)
 print("PASS preserved structural topology",label,sum(m.values()))
