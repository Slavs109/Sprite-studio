from pathlib import Path
import hashlib,urllib.request
url="https://cdn.mint.gg/free-3d-models/moving-animals/v1/trial/mint-moving-red-fox.glb"
expected="30b300dccee0fcbf9845c3600c0e5a2a3fbdf176a08578f9aef5ec4ed4f28477"
data=urllib.request.urlopen(url,timeout=60).read()
if hashlib.sha256(data).hexdigest()!=expected: raise RuntimeError("Source hash changed; do not rebuild without provenance review")
Path(__file__).with_name("mint-fox.glb").write_bytes(data)
