"""Read back a rendered atlas and verify layout, alpha, timing and provenance hashes."""
from __future__ import annotations
import argparse
from pathlib import Path
import json
import hashlib
import math
from PIL import Image, ImageChops
from sprite_atlas import sha256, STYLES

def require(condition, message):
    if not condition:
        raise ValueError(message)

def validate(directory: Path) -> dict:
    data=json.loads((directory/"atlas.json").read_text(encoding="utf-8"))
    require(data["schema"]=="tinykingdom-sprite-atlas-1","Unexpected manifest schema")
    size=data["size_px"]
    require(size in (128,256,512),"Unsupported dimensions")
    count=data["frame_count"]
    require(count in (8,16,24,32),"Unsupported frame count")
    require(len(data["frames"])==STYLES[data["directions"]]*count,"Incorrect total frames")
    require(len({(f["direction"],f["index"]) for f in data["frames"]})==len(data["frames"]),"Duplicate frame records")
    pages={}
    # Allocate masks where rendered tiles may occupy the texture; the remaining area must be transparent.
    masks={}
    groups={}
    hashes={}
    for page in data["pages"]:
        listed=directory/page["file"]
        require(listed.parent==directory,"Invalid atlas filename")
        require(listed.is_file(),"Page not found")
        require(page["sha256"]==sha256(listed),"Page digest mismatch: "+page["file"])
        im=Image.open(listed)
        im.load()
        require(im.mode=="RGBA" and im.size==(page["width"],page["height"]),"Page dimensions/mode mismatch")
        require(max(im.size)<=data["page_limit_px"],"Page exceeds size limit")
        require(page["file"] not in pages,"Duplicate page entry")
        pages[page["file"]]=im
        masks[page["file"]]=Image.new("L",im.size,0)
    for f in data["frames"]:
        require(f["page"] in pages,"Unlisted atlas page")
        p=pages[f["page"]];mask=masks[f["page"]]
        x,y,w,h=f["rect_px"]
        require((w,h)==(size,size) and x>=0 and y>=0 and x+w<=p.width and y+h<=p.height,"Invalid frame rect")
        require(not mask.crop((x,y,x+w,y+h)).getbbox(),"Overlapping frame rectangles")
        mask.paste(255,(x,y,x+w,y+h))
        im=p.crop((x,y,x+w,y+h))
        alpha=im.getchannel("A")
        bbox=alpha.getbbox()
        require(bool(bbox) and bbox[0]>0 and bbox[1]>0 and bbox[2]<size and bbox[3]<size,"Empty/clipped atlas frame")
        require(list(bbox)==f["content_bbox_px"],"Frame content bounds do not match metadata")
        require(all(0<=v<=size and math.isfinite(v) for v in f["pivot_px"]),"Pivot is outside frame")
        require(all(abs(v/size-q)<1e-6 for v,q in zip(f["pivot_px"],f["pivot_normalized"])),"Normalized pivot mismatch")
        digest=hashlib.sha256(im.tobytes()).hexdigest()
        require(digest==f["frame_pixel_sha256"],"Frame pixel digest mismatch")
        hashes.setdefault(f["direction"],set()).add(digest)
        groups.setdefault(f["direction"],[]).append(f)
    for page,mask in masks.items():
        require(not ImageChops.multiply(pages[page].getchannel("A"),ImageChops.invert(mask)).getbbox(),"Unexpected nontransparent pixels outside frames")
    require({k:len(v) for k,v in hashes.items()}==data["unique_pixel_frames_by_direction"],"Unique frame count mismatch")
    require(any(len(v)>1 for v in hashes.values()),"Static animation in all directions")
    duration=data["source_duration_seconds"]
    require(duration>0 and math.isfinite(duration),"Invalid source duration")
    for group in groups.values():
        group.sort(key=lambda x:x["index"])
        require([x["index"] for x in group]==list(range(count)),"Missing frame")
        times=[f["source_time_seconds"] for f in group]
        require(abs(times[0])<1e-6 and all(a<b for a,b in zip(times,times[1:])),"Invalid sample order")
        require(abs(sum(f["display_duration_seconds"] for f in group)-duration)<1e-5,"Playback duration differs from source")
        require(times[-1]<duration if data["loop"] else abs(times[-1]-duration)<1e-6,"Loop endpoint included or once endpoint absent")
    return {"frames":len(data["frames"]),"pages":len(pages),"directions":len(groups),
            "duration_seconds":duration,"verified_only":True}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    args=p.parse_args()
    print(json.dumps(validate(args.directory.resolve()),indent=2))
