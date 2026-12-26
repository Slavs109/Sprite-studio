"""Produce a multi-angle comparison board from verified sprite atlas pixels."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from validate_atlas import validate

def build(directory:Path, output:Path, index:int, display_size:int, reference:Path|None=None, transparent:bool=False):
    validate(directory)
    if output.exists():
        raise ValueError("Refusing to replace existing preview")
    manifest=json.loads((directory/"atlas.json").read_text())
    if not (0<=index<manifest["frame_count"]):
        raise ValueError("Frame index outside clip")
    frames=[f for f in manifest["frames"] if f["index"]==index]
    pages={p["file"]:Image.open(directory/p["file"]).convert("RGBA") for p in manifest["pages"]}
    cols=min(4,len(frames));rows=math.ceil(len(frames)/cols)
    gutter=20; label_h=35; header_h=55
    board=Image.new("RGBA",(gutter+cols*(display_size+gutter),header_h+rows*(display_size+label_h+gutter)),(0,0,0,0) if transparent else (44,39,45,255))
    draw=ImageDraw.Draw(board)
    try:
        title_font=ImageFont.truetype("DejaVuSans.ttf",20)
        label_font=ImageFont.truetype("DejaVuSans.ttf",15)
    except OSError:
        title_font=ImageFont.load_default()
        label_font=ImageFont.load_default()
    header=f"{manifest['model_name']} • {manifest['clip']} • frame {index} • {manifest['renderer']}"
    draw.text((gutter,14),header,font=title_font,fill="#fbe7bf")
    for i,f in enumerate(frames):
        x,y,w,h=f["rect_px"]
        tile=pages[f["page"]].crop((x,y,x+w,y+h))
        tile=tile.resize((display_size,display_size),Image.Resampling.LANCZOS)
        left=gutter+(i%cols)*(display_size+gutter)
        top=header_h+(i//cols)*(display_size+label_h+gutter)
        if not transparent:
            draw.rounded_rectangle((left,top,left+display_size,top+display_size),radius=9,fill="#554e55")
        board.alpha_composite(tile,(left,top))
        draw.text((left,top+display_size+8),f["direction"].replace("_"," ").title(),font=label_font,fill="#fbe7bf")
    if reference:
        with Image.open(reference) as ref:
            ref=ref.convert("RGBA")
            target_width=round(ref.width*board.height/ref.height)
            ref=ref.resize((target_width,board.height),Image.Resampling.LANCZOS)
            compare=Image.new("RGBA",(target_width+gutter+board.width,board.height),(44,39,45,255))
            compare.alpha_composite(ref,(0,0))
            compare.alpha_composite(board,(target_width+gutter,0))
            board=compare
    output.parent.mkdir(parents=True,exist_ok=True)
    if transparent:board.save(output)
    else:board.convert("RGB").save(output)
    return len(frames)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atlas_directory",type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--index",type=int,default=0)
    parser.add_argument("--display-size",type=int,default=256,choices=(128,256,512))
    parser.add_argument("--reference",type=Path,help="Optional user-provided visual reference at left")
    parser.add_argument("--transparent",action="store_true",help="Preserve alpha on preview without background")
    arg=parser.parse_args()
    print("Angles:",build(arg.atlas_directory.resolve(),arg.output.resolve(),arg.index,arg.display_size,arg.reference,arg.transparent))
