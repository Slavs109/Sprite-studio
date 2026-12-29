"""Materialize the verified GLB shipped as a gzip file in the Git repository."""
import gzip,hashlib,shutil
from pathlib import Path
root=Path(__file__).resolve().parent
archive=root/"ModularKnightV3.glb.gz"
target=root/"ModularKnightV3.glb"
expected=(root/"GLB-SHA256.txt").read_text().split()[0]
tmp=target.with_suffix(".glb.tmp")
with gzip.open(archive,"rb") as src,tmp.open("wb") as dst:shutil.copyfileobj(src,dst)
if hashlib.sha256(tmp.read_bytes()).hexdigest()!=expected:
    tmp.unlink()
    raise SystemExit("GLB checksum failed")
tmp.replace(target)
print(f"Verified {target.name}")
