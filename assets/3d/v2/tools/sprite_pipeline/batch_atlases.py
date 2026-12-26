"""Generate requested character/clip/angle/size matrix from a declarative manifest."""
from __future__ import annotations
import argparse
import itertools
import json
from pathlib import Path
import subprocess
import sys
from sprite_atlas import HERE, sha256, valid_name
from validate_atlas import validate

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--resume",action="store_true",help="Skip only verified, matching existing jobs; never overwrite")
    p.add_argument("--dry-run",action="store_true")
    args=p.parse_args()
    manifest=args.manifest.resolve()
    settings=json.loads(manifest.read_text(encoding="utf-8"))
    if settings["version"]!=1:
        raise SystemExit("Unknown manifest version")
    defaults=settings.get("defaults",{})
    planned=[]
    for character in settings["characters"]:
        cid=valid_name(character["id"])
        path=(manifest.parent/character["model"]).resolve()
        if not path.is_file():
            raise SystemExit(f"Missing source model {path}")
        options={**defaults,**character.get("options",{})}
        for clip,size,direction,count in itertools.product(character["clips"],options.get("sizes",[256]),
                options.get("directions",["8"]),options.get("frames",[16])):
            clip=valid_name(clip)
            direction=valid_name(str(direction))
            if direction not in ("4","8","iso4","iso8"):
                raise SystemExit("Unsupported direction mode")
            if size not in (128,256,512) or count not in (8,16,24,32):
                raise SystemExit("Unsupported frame/size count")
            out=args.output.resolve()/cid/clip/f"{size}px-{direction}-{count}f"
            once=clip in character.get("once",[])
            c={"output":out,"model":path,"clip":clip,"size":size,"directions":direction,"frames":count,
               "engine":options.get("engine","eevee"),"ortho_scale":float(options.get("ortho_scale",2.9)),
               "target_height":float(options.get("target_height",1.1)),"once":once,
               "gif":options.get("gif",False),"blender":options.get("blender","blender"),
               "threads":int(options.get("threads",2)),"samples":int(options.get("samples",32)),
               "max_page":int(options.get("max_page",2048)),"padding":int(options.get("padding",2))}
            planned.append(c)
    if len({str(c["output"]) for c in planned})!=len(planned):
        raise SystemExit("Duplicate output jobs")
    print(f"Planned {len(planned)} render/pack jobs ({sum(c['frames']*(8 if c['directions'].endswith('8') else 4) for c in planned)} frames).",flush=True)
    if args.dry_run:
        for c in planned: print(c["output"])
        return
    for i,c in enumerate(planned,1):
        out=c["output"]
        if out.exists():
            if not args.resume: raise SystemExit(f"Already exists: {out}")
            validate(out)
            info=json.loads((out/"atlas.json").read_text())
            if (info["source_sha256"]!=sha256(c["model"]) or info["clip"]!=c["clip"] or info["size_px"]!=c["size"]
                or info["frame_count"]!=c["frames"] or info["directions"]!=c["directions"]
                or info["renderer"]!=c["engine"] or info["loop"]==c["once"]
                or info["render_samples"] != (c["samples"] if c["engine"]!="workbench" else None)
                or info["camera"]["ortho_scale_world"]!=c["ortho_scale"] or info["camera"]["target_height_world"]!=c["target_height"]
                or info["page_limit_px"]!=c["max_page"] or info["padding_px"]!=c["padding"] or bool(info.get("gif_preview"))!=c["gif"]):
                raise SystemExit(f"Existing output is stale or mismatched: {out}; use a new directory")
            print(f"{i}/{len(planned)} verified existing {out}",flush=True);continue
        cmd=[sys.executable,str(HERE/"sprite_atlas.py")]
        for k,v in c.items():
            if isinstance(v,bool):
                if v:cmd.append("--"+k.replace("_","-"))
            else:cmd.extend(["--"+k.replace("_","-"),str(v)])
        print(f"{i}/{len(planned)} rendering {out}",flush=True)
        subprocess.run(cmd,check=True)
        validate(out)

if __name__=="__main__":
    main()
