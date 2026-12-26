"""2D sprite atlases rendered from the same 3D models.

  python 3D/tools/sprites.py --character base_peasant --clips idle walk_fwd --directions 8 --frames 8 --sizes 512 256 128
  python 3D/tools/sprites.py --lod3          (8-direction billboards for every citizen, used by Godot)
"""
import argparse, json, math, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from PIL import Image
import render as R

ROOT = R.LIB.parent
DIRS = {1: ["s"], 4: ["s","e","n","w"], 8: ["s","se","e","ne","n","nw","w","sw"]}
SPAN, CENTRE = 2.7, 1.12          # metres across one cell, height of the cell centre
VIEWS = {"side": (8, 0), "topdown": (35, 0), "iso": (30, 45)}   # camera tilt, direction offset

def render_character(character, clips, directions, frames, sizes, view, samples, out_dir, name=None):
    tilt, offset = VIEWS[view]
    size = max(sizes)
    R.stage(size, size, SPAN, (0, 0, CENTRE), samples, floor=False, tilt_deg=tilt, transparent=True)
    rig, _ = R.load(R.char(character))
    _, library = R.load(R.GLB/"animations.glb", (100, 0, 0))
    info = json.loads((R.LIB/"exports/godot/clips.json").read_text())
    pivot = [0.5, round(0.5 + CENTRE*math.cos(math.radians(tilt))/SPAN, 4)]
    tmp = Path(tempfile.mkdtemp())
    for clip in clips:
        act = library[clip]; first, last = act.frame_range
        n = frames or max(1, round((last-first)/3))
        dirs = DIRS[directions]
        cells = []
        for d, dname in enumerate(dirs):
            for f in range(n):
                pos = first + (last-first)*f/(n if info[clip]["loop"] else max(1, n-1))
                R.pose(rig, act, round(pos))
                rig.rotation_euler.z = math.radians(d*360/len(dirs) + offset)
                R.shot(tmp/"cell.png")
                cells.append(Image.open(tmp/"cell.png").convert("RGBA"))
        for s in sizes:
            atlas = Image.new("RGBA", (s*n, s*len(dirs)))
            for i, cell in enumerate(cells):
                atlas.paste(cell.resize((s, s), Image.LANCZOS) if s != size else cell, ((i % n)*s, (i//n)*s))
            stem = name or f"{character}_{clip}_{view}_{len(dirs)}dir_{s}"
            out_dir.mkdir(parents=True, exist_ok=True)
            atlas.save(out_dir/f"{stem}.png")
            meta = {"image": f"{stem}.png", "character": character, "clip": clip, "view": view, "cell": [s, s],
                    "frames": n, "directions": dirs, "layout": "one row per direction, frames left to right",
                    "frame_duration_ms": round(info[clip]["seconds"]*1000/n, 2), "loop": info[clip]["loop"],
                    "pivot": pivot, "pixels_per_metre": round(s/SPAN, 2)}
            mdir = ROOT/"2D/metadata" if out_dir.is_relative_to(ROOT/"2D") else out_dir
            mdir.mkdir(parents=True, exist_ok=True)
            (mdir/f"{stem}.json").write_text(json.dumps(meta, indent=1)+"\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--character", default="base_peasant")
    ap.add_argument("--clips", nargs="+", default=["idle"])
    ap.add_argument("--directions", type=int, choices=[1, 4, 8], default=8)
    ap.add_argument("--frames", type=int, default=8, help="8, 16, 24, 32 ... (0 = 10 per second)")
    ap.add_argument("--sizes", type=int, nargs="+", default=[256, 128])
    ap.add_argument("--view", choices=list(VIEWS), default="topdown")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--lod3", action="store_true")
    a = ap.parse_args()
    if a.lod3:
        for p in sorted((R.GLB/"professions").glob("*.glb")):
            render_character(p.stem, ["idle"], 8, 1, [128], "topdown", 8, R.LIB/"lod/lod3", name=p.stem)
    else:
        render_character(a.character, a.clips, a.directions, a.frames, a.sizes, a.view, a.samples,
                         ROOT/"2D/sprite_atlases"/a.character)
