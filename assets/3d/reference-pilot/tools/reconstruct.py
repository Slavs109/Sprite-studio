import sys,os,time,resource
from pathlib import Path
import torch
from PIL import Image
import numpy as np
sys.path.insert(0,os.environ['TRIPOSR_SOURCE'])
from tsr.system import TSR
root=Path(__file__).parent
torch.set_num_threads(6);torch.set_num_interop_threads(2)
print('Loading local TripoSR weight file...',flush=True)
t=time.monotonic()
model=TSR.from_pretrained(str(root/'model'),config_name='config.yaml',weight_name='model.ckpt')
model.renderer.set_chunk_size(8192);model.eval()
print(f'Loaded in {time.monotonic()-t:.1f}s, processor CPU',flush=True)
with torch.inference_mode():
    t=time.monotonic()
    cached=root/'scene_codes.pt'
    if cached.exists():
        scene_codes=torch.load(cached,weights_only=True,map_location='cpu')
    else:
        scene_codes=model([Image.open(root/'peasant-model-input.png').convert('RGB')],device='cpu')
        torch.save(scene_codes,cached)
    print(f'Image-to-3D inference completed in {time.monotonic()-t:.1f}s, feature shape {tuple(scene_codes.shape)}',flush=True)
    res=int(os.environ.get('MC_RES','128'))
    t=time.monotonic()
    mesh=model.extract_mesh(scene_codes,True,resolution=res)[0]
    print(f'Extracted {len(mesh.vertices)} vertices, {len(mesh.faces)} triangles in {time.monotonic()-t:.1f}s',flush=True)
    # Make mesh orientation/normals consistent before Blender.
    mesh.fix_normals()
    mesh.export(root/f'peasant-reconstructed-{res}.glb')
    print('Mesh bounds',mesh.bounds.tolist(),'watertight',mesh.is_watertight,'components',len(mesh.split(only_watertight=False)),flush=True)
    print('Peak RSS KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
