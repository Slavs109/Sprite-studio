"""Rebuilds everything in assets/medieval-paper-craft from its source folder. The same input always gives the same files.

usage: python tools/medieval_paper_craft/build.py        (needs requirements-art.txt)
"""
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import animate  # noqa: E402
import cutout  # noqa: E402
import knight  # noqa: E402

PACK = HERE.parents[1] / "assets" / "medieval-paper-craft"
VERSION = "1.0.0"
GAP = 4                 # empty pixels between drawings in the packed atlas
WIDTH = 2048
FOLDERS = {"character": "characters", "animal": "animals", "building": "buildings", "prop": "props",
           "equipment": "equipment", "effect": "effects"}
ORIGIN = "Medieval paper-craft draft pack supplied by the project owner (generated artwork)"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(array, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(array).save(path, compress_level=9)


def pack(sizes, width):
    """Shelf packing, tallest first. name -> x, y, and the height used."""
    x = y = shelf = GAP
    y, shelf, spots = GAP, 0, {}
    for name, (w, h) in sorted(sizes.items(), key=lambda s: (-s[1][1], s[0])):
        if x + w + GAP > width:
            x, y, shelf = GAP, y + shelf + GAP, 0
        spots[name] = (x, y)
        x, shelf = x + w + GAP, max(shelf, h)
    return spots, y + shelf + GAP


def shape_of(image, kind):
    """Where it stands, what can be touched, and the ground it covers."""
    solid = image[..., 3] > 128
    ys, xs = np.nonzero(solid)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    if kind in ("equipment", "effect"):
        pivot = [(x0 + x1) / 2.0, (y0 + y1) / 2.0]
        return pivot, [x0, y0, x1 - x0, y1 - y0], None
    pivot = list(animate.foot_of(image)) if kind in ("character", "animal") else [(x0 + x1) / 2.0, float(y1)]
    deep = max(8, round((y1 - y0) * (0.12 if kind in ("character", "animal") else 0.2)))
    base = np.nonzero(solid[y1 - deep:y1].any(0))[0]
    return pivot, [x0, y0, x1 - x0, y1 - y0], [int(base.min()), y1 - deep, int(base.max() - base.min() + 1), deep]


def tres_frames(name):
    """A SpriteFrames resource. Paths are relative, so the folder works anywhere inside a Godot project."""
    w, h = animate.CELL
    parts = ['[gd_resource type="SpriteFrames" load_steps=%d format=3]\n' % (sum(animate.COUNT.values()) + 2),
             '[ext_resource type="Texture2D" path="../../sheets/%s.png" id="1"]\n' % name]
    rows = []
    for row, (clip, count) in enumerate(animate.COUNT.items()):
        for i in range(count):
            parts.append('[sub_resource type="AtlasTexture" id="%s_%d"]\natlas = ExtResource("1")\nregion = Rect2(%d, %d, %d, %d)\nfilter_clip = true\n'
                         % (clip, i, i * w, row * h, w, h))
        frames = ", ".join('{\n"duration": 1.0,\n"texture": SubResource("%s_%d")\n}' % (clip, i) for i in range(count))
        rows.append('{\n"frames": [%s],\n"loop": %s,\n"name": &"%s",\n"speed": %.1f\n}' % (frames, str(animate.LOOP[clip]).lower(), clip, animate.FPS[clip]))
    return "\n".join(parts) + "\n[resource]\nanimations = [" + ", ".join(rows) + "]\n"


def tres_tile(x, y, w, h):
    return ('[gd_resource type="AtlasTexture" load_steps=2 format=3]\n\n[ext_resource type="Texture2D" path="../../atlas/medieval-paper-craft.png" id="1"]\n\n'
            '[resource]\natlas = ExtResource("1")\nregion = Rect2(%d, %d, %d, %d)\nfilter_clip = true\n' % (x, y, w, h))


def main():
    source = PACK / "source"
    for old in ("sprites", "sheets", "atlas", "godot"):
        shutil.rmtree(PACK / old, ignore_errors=True)
    cuts = cutout.cut_all(source / "atlas.png")
    foot = (animate.CELL[0] / 2, animate.CELL[1] - animate.ANCHOR_UP)
    painted = knight.frames(source / "previews" / "knight_attack.gif", animate.CELL, foot)
    spots, height = pack({n: (a.shape[1], a.shape[0]) for n, (a, _) in cuts.items()}, WIDTH)
    height = (height + 3) // 4 * 4
    page = np.zeros((height, WIDTH, 4), np.uint8)
    assets, rows = [], []
    for name, (image, box) in cuts.items():
        kind = cutout.kind_of(name)
        image = animate.bleed(image)
        path = PACK / "sprites" / FOLDERS[kind] / (name + ".png")
        save(image, path)
        h, w = image.shape[:2]
        x, y = spots[name]
        page[y:y + h, x:x + w] = image
        pivot, touch, ground = shape_of(image, kind)
        entry = dict(id="medieval_paper_craft." + name, name=name, kind=kind, file=path.relative_to(PACK).as_posix(),
                     size=[w, h], source_box=list(box), pivot_px=pivot, pivot=[round(pivot[0] / w, 4), round(pivot[1] / h, 4)],
                     hitbox=touch, footprint=ground, atlas_region=[x, y, w, h],
                     godot="godot/textures/%s.tres" % name, sha256=digest(path))
        tile = PACK / "godot" / "textures" / (name + ".tres")
        tile.parent.mkdir(parents=True, exist_ok=True)
        tile.write_text(tres_tile(x, y, w, h), encoding="utf-8", newline="\n")
        if name in animate.RIGS:
            sheet, marks = animate.sheet(name, cuts[name][0], {"action": painted} if name == "knight" else None)
            target = PACK / "sheets" / (name + ".png")
            save(sheet, target)
            frames = PACK / "godot" / "frames" / (name + ".tres")
            frames.parent.mkdir(parents=True, exist_ok=True)
            frames.write_text(tres_frames(name), encoding="utf-8", newline="\n")
            clips = {}
            for row, (clip, count) in enumerate(animate.COUNT.items()):
                clips[clip] = dict(row=row, frames=count, fps=animate.FPS[clip], loop=animate.LOOP[clip], marks=marks[clip])
            clips["action"]["means"] = animate.RIGS[name]["act"]
            if animate.RIGS[name]["act"] in ("attack", "work", "cast", "shoot"):
                clips["action"]["hit_frame"] = animate.HIT
            clips["action"]["made_from"] = "eight painted poses of previews/knight_attack.gif" if name == "knight" else "one drawing, bent and turned"
            entry["animation"] = dict(file="sheets/%s.png" % name, cell=list(animate.CELL), pivot_px=list(foot), clips=clips,
                                      godot="godot/frames/%s.tres" % name, sha256=digest(target))
        assets.append(entry)
        rows.append([path.relative_to(PACK.parents[1]).as_posix(), "source/atlas.png", "Project owner", "Project-owned generated artwork", "", "",
                     "Cut out of the atlas, checkerboard removed, edges cleaned"])
        if "animation" in entry:
            rows.append([(PACK / entry["animation"]["file"]).relative_to(PACK.parents[1]).as_posix(),
                         "source/previews/knight_attack.gif" if name == "knight" else "source/atlas.png", "Project owner",
                         "Project-owned generated artwork", "", "", "Animation frames made from the drawing"])
    save(page, PACK / "atlas" / "medieval-paper-craft.png")
    manifest = dict(schema=1, pack="medieval-paper-craft", version=VERSION, origin=ORIGIN,
                    source=[dict(file="source/" + p.relative_to(source).as_posix(), sha256=digest(p)) for p in
                            (source / "atlas.png", source / "previews" / "knight_attack.gif", source / "manifest.json", source / "README.md")],
                    atlas=dict(file="atlas/medieval-paper-craft.png", size=[WIDTH, height], gap=GAP,
                               sha256=digest(PACK / "atlas" / "medieval-paper-craft.png")),
                    texture=dict(filter="linear", mipmaps=False, fix_alpha_border=True), facing="right", assets=assets)
    (PACK / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n")
    with open(PACK / "GAME_ASSETS.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow("asset_path,source_url,author,license,license_url,attribution,modifications".split(","))
        out.writerows(rows)
    print("%d drawings, %d animated, atlas %dx%d" % (len(assets), sum("animation" in a for a in assets), WIDTH, height))


if __name__ == "__main__":
    main()
