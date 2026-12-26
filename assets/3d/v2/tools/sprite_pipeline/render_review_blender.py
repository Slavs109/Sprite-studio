"""Render consistent, labeled visual-review inputs for a growing role library."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import time
from types import SimpleNamespace
import traceback

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,str(Path(__file__).resolve().parent))
from render_blender import configure_stage, choose_rig, hide_unrelated, activate_clip, activate_related_tracks

REVIEW_VIEWS=("front_three_quarter","side","rear")
VIEWS=(("front",0.),("front_three_quarter",35.),("right",90.),("side",90.),("rear",180.),("left",270.))

def parse():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--library",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--expected",type=int,default=0,help="Wait until this many complete source GLBs are rendered")
    p.add_argument("--timeout-sec",type=int,default=300)
    p.add_argument("--size",type=int,choices=(128,256,512),default=256)
    p.add_argument("--engine",choices=("workbench","cycles","eevee"),default="workbench")
    p.add_argument("--samples",type=int,default=16)
    p.add_argument("--target-height",type=float,default=1.1)
    p.add_argument("--ortho-scale",type=float,default=3.0)
    p.add_argument("--elevation",type=float,default=10.)
    p.add_argument("--views",nargs="+",choices=tuple(name for name,_ in VIEWS),default=list(REVIEW_VIEWS))
    return p.parse_args(sys.argv[sys.argv.index("--")+1:])

def complete_glb(path):
    try:
        with path.open("rb") as f:
            header=f.read(12)
        if len(header)!=12:return False
        magic,version,length=struct.unpack("<4sII",header)
        return magic==b"glTF" and version==2 and length==path.stat().st_size
    except (FileNotFoundError, OSError):
        return False

def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def set_camera(camera, args, angle):
    el=math.radians(args.elevation);az=math.radians(angle)
    target=Vector((0,0,args.target_height))
    camera.location=target+Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*7
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.view_layer.update()

def main():
    args=parse()
    args.output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    camera=configure_stage(scene,SimpleNamespace(engine=args.engine,samples=args.samples,size=args.size,
                                                ortho_scale=args.ortho_scale,target_height=args.target_height))
    stage_objects={obj.as_pointer() for obj in scene.objects}
    manifest_path=args.output/"review_frames.json"
    records={}
    failures={}
    attempts={}
    started=time.monotonic()
    while True:
        candidates=sorted(args.library.glob("*.glb"))
        for path in candidates:
            if path.name in records or attempts.get(path.name,0)>=2 or not complete_glb(path):continue
            attempts[path.name]=attempts.get(path.name,0)+1
            source_digest=digest(path)
            # One model in scene at a time; preserve shared lighting/camera.
            try:
                bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
                rig=choose_rig(scene,"")
                hide_unrelated(scene,rig)
                start,end,clip=activate_clip(scene,rig,"idle")
                activate_related_tracks(scene,rig,"idle",start,end)
                scene.frame_set(math.floor(start),subframe=start-math.floor(start))
                item={"source":path.name,"source_sha256":source_digest,"clip":clip,
                      "source_frame":start,"angles":[]}
                for view,angle in VIEWS:
                    if view not in args.views: continue
                    set_camera(camera,args,angle)
                    fn=f"{path.stem}.{view}.png"
                    scene.render.filepath=str((args.output/fn).resolve())
                    bpy.ops.render.render(write_still=True)
                    pivot=world_to_camera_view(scene,camera,Vector((0.,0.,0.)))
                    item["angles"].append({"view":view,"degrees":angle,"file":fn,
                                          "sha256":digest(args.output/fn),
                                          "pivot_px":[round(pivot.x*args.size,4),round((1-pivot.y)*args.size,4)]})
                if digest(path)!=source_digest:
                    raise ValueError(f"Source changed while rendering {path.name}")
                records[path.name]=item
                failures.pop(path.name,None)
                print(f"REVIEW_RENDERED {path.name} {len(records)}/{args.expected or len(candidates)}",flush=True)
            except Exception:
                failures[path.name]=traceback.format_exc()
                print(f"REVIEW_ERROR {path.name}\n{failures[path.name]}",flush=True)
            finally:
                for obj in list(scene.objects):
                    if obj.as_pointer() not in stage_objects:
                        bpy.data.objects.remove(obj,do_unlink=True)
                # Remove orphan Actions, materials, meshes, etc. between models to bound memory.
                bpy.data.orphans_purge(do_recursive=True)
                manifest_path.write_text(json.dumps({"schema":"tinykingdom-role-review-1","renderer":args.engine,
                  "size_px":args.size,"camera":{"ortho_scale":args.ortho_scale,"target_height":args.target_height,
                  "elevation":args.elevation},"models":list(records.values()),"failures":failures},indent=2)+"\n")
        if args.expected<=0 or len(records)>=args.expected:break
        if len(records)+sum(attempts.get(p.name,0)>=2 and p.name in failures for p in candidates)>=args.expected:
            raise RuntimeError(f"Repeated render errors; no unchanged retry: {list(failures)}")
        if time.monotonic()-started>args.timeout_sec:
            raise RuntimeError(f"Timed out after {len(records)}/{args.expected} model renders; failures: {list(failures)}")
        time.sleep(1.0)
    if failures:raise RuntimeError(f"Some models failed: {list(failures)}")
    print("ROLE_REVIEW_COMPLETE",len(records),flush=True)

if __name__=="__main__":main()
