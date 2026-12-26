"""Render and pack actual Blender 3D animation frames into transparent sprite atlas pages."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from PIL import Image

HERE = Path(__file__).resolve().parent
STYLES = {"4":4,"8":8,"iso4":4,"iso8":8}

def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def valid_name(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+",value) or value in (".",".."):
        raise argparse.ArgumentTypeError("Use an identifier containing letters, digits, _, -, or .")
    return value

def validate_frame(path: Path, size: int) -> Image.Image:
    image = Image.open(path)
    if image.mode != "RGBA" or image.size != (size,size):
        raise ValueError(f"Not a {size}px RGBA render: {path.name} ({image.mode}, {image.size})")
    image.load()
    alpha = image.getchannel("A")
    bounds = alpha.getbbox()
    if not bounds:
        raise ValueError(f"Empty render: {path.name}")
    if bounds[0] == 0 or bounds[1] == 0 or bounds[2] == size or bounds[3] == size:
        raise ValueError(f"Character touches image border in {path.name}; increase --ortho-scale/recenter")
    # A sprite must include fully transparent background and some near-opaque character pixels.
    if alpha.getextrema()[0] != 0 or alpha.getextrema()[1] < 245:
        raise ValueError(f"Unexpected background/alpha in {path.name}")
    return image

def pack(work: Path, dest: Path, data: dict, max_page: int, padding: int,
         gif: bool=False, preview_direction: str="front", gif_transparent:bool=False) -> dict:
    size = data["size_px"]
    expected = STYLES[data["directions"]]*data["frame_count"]
    frames = data["frames"]
    if len(frames) != expected or len({(f["direction"],f["index"]) for f in frames}) != expected:
        raise ValueError("Missing or duplicate direction/frame records")
    groups: dict[str,list[int]] = {}
    for f in frames:
        groups.setdefault(f["direction"],[]).append(f["index"])
    if len(groups) != STYLES[data["directions"]] or any(sorted(indices) != list(range(data["frame_count"])) for indices in groups.values()):
        raise ValueError("Direction frame indices are not contiguous")
    step = size + 2*padding
    cols = max_page // step
    if cols < 1:
        raise ValueError("Page too small for a frame plus padding")
    cap = cols*cols
    dest.mkdir(parents=True,exist_ok=True)
    output = {**data,"schema":"tinykingdom-sprite-atlas-1","padding_px":padding,"page_limit_px":max_page,"pages":[],"frames":[]}
    images_for_gif = []
    hashes_by_direction = {name:set() for name in groups}
    for offset in range(0,len(frames),cap):
        block = frames[offset:offset+cap]
        ncols = min(cols,len(block))
        rows = math.ceil(len(block)/ncols)
        atlas = Image.new("RGBA",(ncols*step,rows*step))
        page_filename = f"atlas_{offset//cap:02}.png"
        for i,frame in enumerate(block):
            src = work/frame["file"]
            if src.parent != work:
                raise ValueError("Frame filename must be local to render directory")
            im = validate_frame(src,size)
            left,top = (i%ncols)*step+padding,(i//ncols)*step+padding
            # No resampling, preserving straight RGBA and anti-aliased edges.
            atlas.paste(im,(left,top))
            pivot = frame["pivot_px"]
            if not all(0 <= v <= size for v in pivot):
                raise ValueError(f"Pivot outside frame: {frame['file']}")
            digest = hashlib.sha256(im.tobytes()).hexdigest()
            hashes_by_direction[frame["direction"]].add(digest)
            output["frames"].append({
                **{k:v for k,v in frame.items() if k!="file"},
                "page":page_filename,"rect_px":[left,top,size,size],
                "pivot_normalized":[pivot[0]/size,pivot[1]/size],
                "content_bbox_px":list(im.getchannel("A").getbbox()),
                "frame_sha256":sha256(src),
                "frame_pixel_sha256":digest,
                "display_duration_seconds":0 if not data["loop"] and frame["index"] == data["frame_count"]-1 else data["frame_duration_seconds"],
            })
            if gif and frame["direction"] == preview_direction:
                if gif_transparent:
                    # GIF supports binary alpha only, reserve index 255 for transparent pixels.
                    palette_frame=im.convert("RGB").quantize(colors=255,method=Image.Quantize.MEDIANCUT)
                    palette_frame.paste(255,mask=im.getchannel("A").point(lambda a:255 if a<128 else 0))
                    palette_frame.info["transparency"]=255
                    images_for_gif.append(palette_frame)
                else:
                    background = Image.new("RGBA",im.size,(43,40,49,255))
                    background.alpha_composite(im)
                    images_for_gif.append(background.convert("RGB"))
        atlas.save(dest/page_filename,optimize=False)
        output["pages"].append({"file":page_filename,"width":atlas.width,"height":atlas.height,"sha256":sha256(dest/page_filename)})
    output["unique_pixel_frames_by_direction"] = {name:len(hashes) for name,hashes in hashes_by_direction.items()}
    if all(count<2 for count in output["unique_pixel_frames_by_direction"].values()):
        raise ValueError("Animation renders are static across every direction; inspect the active action/track")
    if gif:
        if not images_for_gif:
            raise ValueError(f"No preview direction {preview_direction!r}; choose {list(groups)}")
        # GIF records centiseconds. Distribute rounding over frames to preserve total cycle time.
        dt_ms = data["frame_duration_seconds"]*1000
        delays = [max(10,10*(round((i+1)*dt_ms/10)-round(i*dt_ms/10)))
                  for i in range(len(images_for_gif))]
        if not data["loop"]:
            delays[-1]=10  # final held pose sample, minimal positive GIF delay
        images_for_gif[0].save(dest/"preview.gif",save_all=True,append_images=images_for_gif[1:],duration=delays,
                               disposal=2,optimize=False,**({"loop":0} if data["loop"] else {}),**({"transparency":255} if gif_transparent else {}))
        output["gif_preview"]={"file":"preview.gif","direction":preview_direction,"frame_count":len(images_for_gif),"frame_durations_ms":delays,"transparency":"binary_alpha_128" if gif_transparent else "neutral_background"}
    (dest/"atlas.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
    return output

def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",required=True,type=Path,help="Rigged .glb or editable .blend")
    p.add_argument("--clip",required=True,type=valid_name,help="Exact Action or NLA track")
    p.add_argument("--output",required=True,type=Path,help="New destination directory")
    p.add_argument("--size",type=int,choices=(128,256,512),default=256)
    p.add_argument("--frames",type=int,choices=(8,16,24,32),default=16)
    p.add_argument("--directions",choices=tuple(STYLES),default="8")
    p.add_argument("--engine",choices=("eevee","cycles","workbench"),default="eevee")
    p.add_argument("--samples",type=int,default=32)
    p.add_argument("--ortho-scale",type=float,default=2.9,help="Fixed world-unit camera width/height, use same for all citizens")
    p.add_argument("--target-height",type=float,default=1.1,help="Fixed camera target height above pivot, world units")
    p.add_argument("--elevation",type=float)
    p.add_argument("--pivot",nargs=3,type=float,default=(0.,0.,0.),help="Ground anchor, world XYZ")
    p.add_argument("--rig",default="",help="Armature name if file contains multiple")
    p.add_argument("--max-page",type=int,default=2048)
    p.add_argument("--padding",type=int,default=2)
    p.add_argument("--blender",default="blender",help="Blender executable")
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--once",action="store_true",help="Include final frame rather than sample looping endpoint exclusively")
    p.add_argument("--gif",action="store_true")
    p.add_argument("--gif-transparent",action="store_true",help="GIF preview with binary-alpha transparency rather than neutral backdrop")
    p.add_argument("--preview-direction",default=None)
    p.add_argument("--keep-frames",action="store_true")
    return p

def main():
    args = parser().parse_args()
    model = args.model.resolve()
    dest = args.output.resolve()
    if not model.is_file() or model.suffix.lower() not in (".blend",".glb"):
        raise SystemExit("--model must be an existing .blend or .glb")
    if dest.exists():
        raise SystemExit("--output must not exist; choose a new directory")
    if args.ortho_scale <= 0 or args.target_height < 0 or not (0 <= args.padding <= 16) or args.max_page not in (512,1024,2048,4096):
        raise SystemExit("Invalid camera/page settings")
    if args.max_page < args.size+2*args.padding:
        raise SystemExit("Frame plus padding exceeds page size")
    if args.threads < 1 or args.samples < 1:
        raise SystemExit("Threads and samples must be positive")
    source_sha = sha256(model)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".sprite-atlas-",dir=dest.parent) as tmp:
        work = Path(tmp)/"frames"
        out = Path(tmp)/"output"
        cmd = [args.blender,"-b"]
        if model.suffix.lower()==".blend":
            cmd += [str(model)]
        cmd += ["-t",str(args.threads),"--python-exit-code","1","--python",str(HERE/"render_blender.py"),"--",
                "--model",str(model),"--work",str(work),"--clip",args.clip,"--size",str(args.size),
                "--frames",str(args.frames),"--directions",args.directions,"--engine",args.engine,
                "--samples",str(args.samples),"--ortho-scale",str(args.ortho_scale),"--target-height",str(args.target_height),
                "--pivot",*(str(v) for v in args.pivot)]
        if args.elevation is not None: cmd += ["--elevation",str(args.elevation)]
        if args.rig: cmd += ["--rig",args.rig]
        if not args.once: cmd += ["--loop"]
        # Never run an implicit script stored in an untrusted .blend. Blender disables autoexec by default.
        cmd.insert(2,"--disable-autoexec")
        env = os.environ.copy()
        cache = Path(tmp)/"cache"
        cache.mkdir()
        config = Path(tmp)/"config"
        config.mkdir()
        env["XDG_CONFIG_HOME"] = str(config)
        env["XDG_CACHE_HOME"] = str(cache)
        subprocess.run(cmd,check=True,env=env)
        data = json.loads((work/"render.json").read_text(encoding="utf-8"))
        if sha256(model) != source_sha:
            raise ValueError("Source model changed while rendering; rerun from a stable file")
        data["source_sha256"] = source_sha
        direction = args.preview_direction or ("front_right" if args.directions == "iso4" else "front")
        manifest = pack(work,out,data,args.max_page,args.padding,args.gif or args.gif_transparent,direction,args.gif_transparent)
        if args.keep_frames:
            shutil.copytree(work,out/"frames")
        out.rename(dest)
    print(f"Packed {len(manifest['frames'])} real 3D renders into {len(manifest['pages'])} transparent atlas pages: {dest}")

if __name__ == "__main__":
    main()
