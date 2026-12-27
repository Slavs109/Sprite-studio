"""Bounded CPU reconstruction of the farmer in the approved original atlas.

Upstream TripoSR MIT https://github.com/VAST-AI-Research/TripoSR/tree/107cefdc244c39106fa830359024f6a2f1c78871
Official weights MIT https://huggingface.co/stabilityai/TripoSR/tree/5b521936b01fbe1890f6f9baed0254ab6351c04a
No weights included; no external inference service. Outputs are experimental, not rigged or approved.
"""
import hashlib, json, sys, types, os
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from skimage.measure import marching_cubes as sk_mc
from huggingface_hub import hf_hub_download

torch.set_num_threads(4)
torch.set_num_interop_threads(1)
torch.manual_seed(0)
np.random.seed(0)

# Upstream torchmcubes default expects reversed vertex indices relative to skimage.
# CPU-only adapter avoids compiling CUDA/C++ extension; upstream isosurface helper
# reverses coordinates. Return matching ordering and int64 triangular face indices.
def mc(level, threshold):
    v, f, _, _ = sk_mc(level.detach().cpu().numpy(), threshold, allow_degenerate=False)
    return torch.from_numpy(v[:, ::-1].copy()).float(), torch.from_numpy(f.copy()).long()
m = types.ModuleType("torchmcubes")
m.marching_cubes = mc
sys.modules["torchmcubes"] = m
# Upstream imports rembg for optional background removal; this path only uses original alpha.
# Deliberately fail if any background-removal function is accidentally called.
r = types.ModuleType("rembg")
def unavailable(*a, **kw): raise RuntimeError("Only approved original alpha is used")
r.remove = r.new_session = unavailable
sys.modules["rembg"] = r

from tsr.system import TSR
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection

src = Path(sys.argv[1])
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
sha = hashlib.sha256(src.read_bytes()).hexdigest()
subject=sys.argv[3] if len(sys.argv)>3 else "farmer"
assert sha == ("1ce47ce6c2c28e7c8c338b9c27a6285134717eab64b15e5c6191485170f26f28" if subject=="head" else "0b7aa78e4a38c43e1dd9d500164154b19714995945bbf3c53e2cf46ae7d336cf")
im = Image.open(src).convert("RGBA")
assert im.size == ((1312,1199) if subject=="head" else (1536,1024))
box={"farmer":(0,0,512,490),"merchant":(1024,490,1536,1024),"head":(0,0,1312,1199)}[subject]
crop=im.crop(box)
# First quadrant contains one complete farmer and pitchfork, not the lower row.
# Use original alpha, fit the subject inside a square gray image.
alpha = crop.getchannel("A")
bbox = alpha.point(lambda x: 255 if x >= 110 else 0).getbbox()
assert bbox is not None
crop = crop.crop(bbox)
crop.thumbnail((440,440), Image.Resampling.LANCZOS)
canvas = Image.new("RGBA",(512,512),(128,128,128,255))
canvas.alpha_composite(crop,((512-crop.width)//2,(512-crop.height)//2))
canvas = canvas.convert("RGB")
canvas.save(out/"input.png")
print("CROP",bbox, "size",crop.size,flush=True)

rev = "5b521936b01fbe1890f6f9baed0254ab6351c04a"
cfg=hf_hub_download("stabilityai/TripoSR","config.yaml",revision=rev)
weights=hf_hub_download("stabilityai/TripoSR","model.ckpt",revision=rev)
assert Path(cfg).parent == Path(weights).parent
print("MODEL FILES READY",flush=True)
model=TSR.from_pretrained(str(Path(cfg).parent),config_name="config.yaml",weight_name="model.ckpt")
model.eval()
model.renderer.set_chunk_size(8192)
with torch.no_grad():
    codes=model([canvas], device="cpu")
    print("INFERENCE COMPLETE",flush=True)
    mesh=model.extract_mesh(codes,has_vertex_color=True,resolution=192 if subject=="head" else 128)[0]
assert len(mesh.vertices)>100 and len(mesh.faces)>100 and np.all(mesh.extents>0.01)
mesh.fix_normals()
mesh.export(out/(subject+".glb"))
mesh.export(out/(subject+".obj"))
print("MESH EXTRACTED",len(mesh.vertices),len(mesh.faces),mesh.extents.tolist(),flush=True)

# Render actual mesh geometry (not NeRF images or reference projections) using
# independent orthographic face polygons and vertex colors from the output.
v=np.asarray(mesh.vertices); f=np.asarray(mesh.faces); col=np.asarray(mesh.visual.vertex_colors)[:,:3]/255
v = v-v.mean(axis=0); v /= np.max(np.ptp(v,axis=0))
fig, axes=plt.subplots(1,4,figsize=(14,4),facecolor="#e6e6e6")
axes[0].imshow(canvas); axes[0].axis("off"); axes[0].set_title("Source crop")
for ax,angle in zip(axes[1:], [0,90,180]):
    th=np.radians(angle)
    # TripoSR mesh native coordinates. Three independent object-axis views.
    R=np.array([[np.cos(th),-np.sin(th),0],[np.sin(th),np.cos(th),0],[0,0,1]])
    p=v@R.T
    poly=p[f][:,:,[0,2]]
    depth=p[f][:,:,1].mean(axis=1)
    order=np.argsort(depth)
    ax.add_collection(PolyCollection(poly[order],facecolors=col[f].mean(axis=1)[order],edgecolors="none"))
    ax.set_xlim(-.8,.8);ax.set_ylim(-.8,.8);ax.set_aspect("equal");ax.axis("off");ax.set_title(f"Geometry {angle}°")
fig.savefig(out/"mesh-views.png",dpi=160,bbox_inches="tight");plt.close(fig)
(out/"manifest.json").write_text(json.dumps({"source_sha256":sha,"crop":box,"subject":subject,"alpha_bbox":bbox,"model_revision":rev,"code_revision":"107cefdc244c39106fa830359024f6a2f1c78871","license":"MIT upstream and model weights","device":"CPU","resolution":192 if subject=="head" else 128,"vertices":len(mesh.vertices),"triangles":len(mesh.faces),"bounds":mesh.bounds.tolist(),"rigged":False,"status":"candidate_not_approved"},indent=2))
