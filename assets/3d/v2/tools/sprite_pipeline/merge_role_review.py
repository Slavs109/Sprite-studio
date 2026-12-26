"""Merge incremental actual role renders, without changing either source collection."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
from role_review import pack
from sprite_atlas import sha256

def read_set(directory:Path,library:Path):
    d=json.loads((directory/"review_frames.json").read_text(encoding="utf-8"))
    if d["failures"]:
        raise ValueError(f"Source review has render errors: {directory}")
    records={}
    for m in d["models"]:
        name=m["source"]
        if name in records:raise ValueError("Duplicate role")
        file=library/name
        if file.parent!=library or not file.is_file() or sha256(file)!=m["source_sha256"]:
            raise ValueError(f"Source model changed/missing {file}")
        if len(m["angles"])!=3:raise ValueError(f"Incomplete angle review {name}")
        for a in m["angles"]:
            f=directory/a["file"]
            if f.parent!=directory or not f.is_file() or sha256(f)!=a["sha256"]:
                raise ValueError(f"Frame changed/missing {f}")
        records[name]=(file,directory,m)
    return d,records

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--original-library",required=True,type=Path)
    p.add_argument("--refined-library",required=True,type=Path)
    p.add_argument("--original-review",required=True,type=Path)
    p.add_argument("--refined-review",required=True,type=Path)
    p.add_argument("--staged-library",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--columns",type=int,default=8)
    p.add_argument("--copy-models",action="store_true",help="Copy GLBs instead of stage symlinks")
    args=p.parse_args()
    ol,rl=args.original_library.resolve(),args.refined_library.resolve()
    od,o=read_set(args.original_review.resolve(),ol)
    rd,r=read_set(args.refined_review.resolve(),rl)
    for key in ("schema","renderer","size_px","camera"):
        if od[key]!=rd[key]:raise ValueError(f"Cannot merge different camera/render settings: {key}")
    if not set(r)<=set(o):raise ValueError("Refined names not part of original model library")
    if not r:raise ValueError("No refined roles")
    output=args.output.resolve();stage=args.staged_library.resolve()
    for path in (output,stage):
        if path.exists():raise ValueError(f"Refuse overwrite: {path}")
        path.mkdir(parents=True)
    model_set={**o,**r}
    for name,(source,review,record) in sorted(model_set.items()):
        dest=stage/name
        if args.copy_models:shutil.copy2(source,dest)
        else:dest.symlink_to(source)
        if sha256(dest)!=record["source_sha256"]:raise ValueError(f"Staged model hash mismatch: {name}")
        for angle in record["angles"]:
            src=review/angle["file"];dst=output/angle["file"]
            if dst.exists():raise ValueError("Duplicate image filenames")
            shutil.copy2(src,dst)
            if sha256(dst)!=angle["sha256"]:raise ValueError("Copied render hash mismatch")
    merged={**od,"models":[model_set[n][2] for n in sorted(model_set)],"failures":{},
            "revision":{"original_roles":len(o),"refined_roles":sorted(r),"unchanged_roles":len(o)-len(r),
                         "exact_hash_verified":True}}
    (output/"review_frames.json").write_text(json.dumps(merged,indent=2)+"\n")
    pack(output,merged,args.columns)
    print(f"Merged {len(model_set)} roles: {len(o)-len(r)} unchanged actual reviews, {len(r)} verified replacements.")
if __name__=="__main__":main()
