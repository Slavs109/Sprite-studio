"""Create actual-model QA contact sheets from Blender role review PNGs."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import math
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont
from sprite_atlas import HERE, sha256, validate_frame

def pack(root:Path,manifest:dict,columns:int=8):
    size=manifest["size_px"]; models=manifest["models"]
    if not models:
        raise ValueError("No role renders to review")
    if len({m["source"] for m in models}) != len(models):
        raise ValueError("Duplicate source role models")
    if manifest["failures"]:
        raise ValueError("Incomplete review: "+str(list(manifest["failures"])))
    # Preserve deterministic role names; profile variants are grouped after professions.
    models=sorted(models,key=lambda m:m["source"])
    cell=size+16;label_h=32;header=58
    try:
        label=ImageFont.truetype("DejaVuSans.ttf",16)
        title=ImageFont.truetype("DejaVuSans.ttf",24)
    except OSError:
        label=ImageFont.load_default();title=label
    def name(m):
        return Path(m["source"]).stem.replace("_sculpt","").replace("_"," ").title()
    views={}
    for m in models:
        if {a["view"] for a in m["angles"]}!={"front_three_quarter","side","rear"} or len(m["angles"])!=3:
            raise ValueError(f"Missing or duplicate views for {m['source']}")
        for a in m["angles"]:
            p=root/a["file"]
            if p.parent!=root or sha256(p)!=a["sha256"]:raise ValueError(f"Render digest mismatch {p.name}")
            views[(m["source"],a["view"])]=validate_frame(p,size)
    for view,text in (("front_three_quarter","3/4 front"),("side","Right profile"),("rear","Rear")):
        rows=math.ceil(len(models)/columns)
        canvas=Image.new("RGBA",(columns*cell+16,header+rows*(cell+label_h)),(53,48,55,255))
        d=ImageDraw.Draw(canvas)
        d.text((18,15),f"{text} · {len(models)} actual 3D character renders · {manifest['renderer']}",font=title,fill="#fff0ce")
        for i,m in enumerate(models):
            x=8+(i%columns)*cell;y=header+(i//columns)*(cell+label_h)
            d.rounded_rectangle((x,y,x+size,y+size),radius=10,fill="#6a646b")
            canvas.alpha_composite(views[(m["source"],view)],(x,y))
            d.text((x+8,y+size+5),name(m),font=label,fill="#fff0ce")
        canvas.convert("RGB").save(root/f"contact_{view}.png")
    print(f"Reviewed {len(models)} actual GLBs, {len(views)} images. 3 contact sheets.")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--library",type=Path)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--expected",type=int,default=0)
    p.add_argument("--timeout-sec",type=int,default=480)
    p.add_argument("--size",type=int,choices=(128,256,512),default=256)
    p.add_argument("--engine",choices=("workbench","cycles","eevee"),default="workbench")
    p.add_argument("--samples",type=int,default=16)
    p.add_argument("--columns",type=int,default=8)
    p.add_argument("--blender",default="blender")
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--ortho-scale",type=float,default=3.0)
    p.add_argument("--target-height",type=float,default=1.1)
    p.add_argument("--pack-only",action="store_true")
    args=p.parse_args()
    root=args.output.resolve()
    if args.pack_only:
        manifest=json.loads((root/"review_frames.json").read_text())
    else:
        if root.exists():raise SystemExit("Output must be a new directory; use --pack-only to pack completed renders")
        if not args.library:raise SystemExit("--library required")
        root.mkdir(parents=True)
        env=os.environ.copy()
        for key,folder in (("XDG_CACHE_HOME","cache"),("XDG_CONFIG_HOME","config")):
            target=root/folder;target.mkdir();env[key]=str(target)
        cmd=[args.blender,"-b","--disable-autoexec","-t",str(args.threads),"--python-exit-code","1",
             "--python",str(HERE/"render_review_blender.py"),"--","--library",str(args.library.resolve()),
             "--output",str(root),"--expected",str(args.expected),"--timeout-sec",str(args.timeout_sec),
             "--size",str(args.size),"--engine",args.engine,"--samples",str(args.samples),
             "--ortho-scale",str(args.ortho_scale),"--target-height",str(args.target_height)]
        subprocess.run(cmd,check=True,env=env)
        manifest=json.loads((root/"review_frames.json").read_text())
    if args.library:
        library=args.library.resolve()
        for item in manifest["models"]:
            source=library/item["source"]
            if source.parent!=library or not source.is_file() or sha256(source)!=item["source_sha256"]:
                raise ValueError(f"Source missing or changed: {source}")
    pack(root,manifest,args.columns)
if __name__=="__main__":main()
