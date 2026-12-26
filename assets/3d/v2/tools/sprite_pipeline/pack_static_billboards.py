"""Pack real, verified static four-angle Blender frames as Godot LOD3 metadata."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image
from sprite_atlas import sha256,validate_frame

DIRECTIONS=("front","right","rear","left")
def read_manifest(render_dir:Path):
    d=json.loads((render_dir/"review_frames.json").read_text(encoding="utf-8"))
    if d["failures"]:raise ValueError(f"Failed renders: {list(d['failures'])}")
    if d["size_px"]!=128:raise ValueError("Static role billboards must use agreed 128px cells")
    if len({m["source"] for m in d["models"]})!=len(d["models"]):raise ValueError("Duplicate source")
    return d

def prepare_one(model:dict, root:Path, source_library:Path, output:Path, data:dict):
    src=source_library/model["source"]
    if src.parent!=source_library or not src.is_file() or sha256(src)!=model["source_sha256"]:
        raise ValueError(f"Source GLB missing or revised: {src.name}")
    views={a["view"]:a for a in model["angles"]}
    if set(views)!=set(DIRECTIONS) or len(model["angles"])!=4:
        raise ValueError(f"Incomplete four-direction static render: {src.name}")
    stem=src.stem+"_lod3";page_file=stem+"_00.png";json_file=stem+".json"
    cell=data["size_px"];padding=2;step=cell+2*padding;atlas=Image.new("RGBA",(step*2,step*2))
    frames=[]
    for i,name in enumerate(DIRECTIONS):
        angle=views[name];frame_path=root/angle["file"]
        if frame_path.parent!=root or sha256(frame_path)!=angle["sha256"]:
            raise ValueError(f"Invalid image digest {frame_path.name}")
        image=validate_frame(frame_path,cell)
        pivot=angle["pivot_px"]
        if len(pivot)!=2 or not all(0<=v<=cell and math.isfinite(v) for v in pivot):
            raise ValueError("Invalid ground pivot")
        x=(i%2)*step+padding;y=(i//2)*step+padding
        atlas.paste(image,(x,y))
        frames.append({"page":0,"index":0,"rect":[x,y,cell,cell],"pivot":pivot,
                       "duration_s":1.0,"clip":"idle","direction":name,
                       "source_png_sha256":angle["sha256"],
                       "pixel_sha256":hashlib.sha256(image.tobytes()).hexdigest()})
    # Deliberate hold semantics: one sample per direction is a static LOD, not animation.
    metadata={"schema":1,"pages":[{"file":page_file,"size":list(atlas.size)}],
              "frames":frames,"loop":False,"static":True,
              "pixels_per_world_unit":cell/data["camera"]["ortho_scale"],
              "source_sha256":model["source_sha256"],"source_role":src.name,
              "source_clip":model["clip"],"source_frame":model["source_frame"],
              "camera":data["camera"],"renderer":data["renderer"]}
    dest=output/page_file;meta=output/json_file
    if dest.exists() or meta.exists():
        raise ValueError(f"Refusing to overwrite existing billboard {src.name}")
    atlas.save(dest)
    metadata["pages"][0]["sha256"]=sha256(dest)
    meta.write_text(json.dumps(metadata,indent=2)+"\n",encoding="utf-8")
    validate_normalized(output/meta.name,src)
    return {"role":src.stem,"source_glb":src.name,"source_sha256":model["source_sha256"],
            "metadata":meta.name,"metadata_sha256":sha256(meta),
            "pages":metadata["pages"],"frame_count":4,"frames_per_direction":1,
            "static":True,"clip":"idle"}

def validate_normalized(path:Path,source:Path):
    d=json.loads(path.read_text())
    if d["schema"]!=1 or not d["static"] or d["loop"] or d["source_sha256"]!=sha256(source):
        raise ValueError(f"Bad static source/schema: {path}")
    if d["pixels_per_world_unit"]<=0 or len(d["pages"])!=1:
        raise ValueError("Bad billboard pages/world scale")
    page=d["pages"][0];f=path.parent/page["file"]
    if f.parent!=path.parent or sha256(f)!=page["sha256"]:raise ValueError("Atlas PNG digest mismatch")
    im=Image.open(f)
    if im.mode!="RGBA" or list(im.size)!=page["size"]:raise ValueError("Atlas PNG size/mode")
    if len(d["frames"])!=4 or {x["direction"] for x in d["frames"]}!=set(DIRECTIONS):
        raise ValueError("Static atlas direction count")
    mask=Image.new("L",im.size,0)
    from PIL import ImageChops
    for frame in d["frames"]:
        x,y,w,h=frame["rect"]
        if frame["index"]!=0 or frame["clip"]!="idle" or frame["duration_s"]<=0 or (w,h)!=(128,128):
            raise ValueError("Invalid static frame")
        if not (0<=x<x+w<=im.width and 0<=y<y+h<=im.height):
            raise ValueError("Invalid atlas region")
        if mask.crop((x,y,x+w,y+h)).getbbox():raise ValueError("Overlapping regions")
        mask.paste(255,(x,y,x+w,y+h))
        tile=im.crop((x,y,x+w,y+h));a=tile.getchannel("A");bounds=a.getbbox()
        if not bounds or min(bounds[0],bounds[1],w-bounds[2],h-bounds[3])<=0:raise ValueError("Empty/clipped region")
        if hashlib.sha256(tile.tobytes()).hexdigest()!=frame["pixel_sha256"]:raise ValueError("Static tile pixel checksum")
    if ImageChops.multiply(im.getchannel("A"),ImageChops.invert(mask)).getbbox():raise ValueError("Nonempty padding")
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--render-directory",type=Path,required=True)
    p.add_argument("--source-library",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--expected",type=int,default=31)
    p.add_argument("--allow-partial",action="store_true")
    args=p.parse_args()
    root=args.render_directory.resolve();library=args.source_library.resolve();out=args.output.resolve()
    d=read_manifest(root)
    if len(d["models"])!=args.expected and not args.allow_partial:raise ValueError("Incomplete billboard render set")
    if out.exists():raise ValueError("Output must be a new directory")
    out.mkdir(parents=True)
    entries=[]
    for role in sorted(d["models"],key=lambda m:m["source"]):
        entries.append(prepare_one(role,root,library,out,d))
    report={"schema":1,"expected_roles":args.expected,"validated_roles":len(entries),"actual_renders":len(entries)*4,
            "representation":"static real-model four-direction idle billboard, 128px tiles",
            "source_library_final_hashes":True,"complete":len(entries)==args.expected,"roles":entries}
    (out/"static_billboard_manifest.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"STATIC_BILLBOARD_PASS {len(entries)}/{args.expected} roles, {len(entries)*4} actual renders")
if __name__=="__main__":main()
