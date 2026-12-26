#!/usr/bin/env python3
"""Select exact final role revisions and assemble LOD1/2-only catalogue.

Validates each selected role against the selected source .blend + reference GLB
before copying. Refined override roles and separately validated core art may
supersede an earlier batch, without accidentally including obsolete geometry.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import sys

HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"tests"))
from validate_glb import Policy,validate,rig_signature,compare_rigs

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy_checked(src,dst,expected):
    if sha(src)!=expected:raise RuntimeError(f"Checksum mismatch: {src.name}")
    dst.parent.mkdir(parents=True,exist_ok=True)
    # Avoid redundant disk storage while preserving exact files. Do not mutate
    # either source or resulting assets in place; immutable build artifacts.
    if dst.exists():
        if sha(dst)==expected:return
        dst.unlink()
    try:os.link(src,dst)
    except OSError:shutil.copy2(src,dst)
    if sha(dst)!=expected:raise RuntimeError(f"Assembly checksum mismatch {dst.name}")

def pick(root,tag):
    return root/tag/"lod_manifest.json"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base-batch",type=pathlib.Path,required=True)
    p.add_argument("--base-sources",type=pathlib.Path,required=True)
    p.add_argument("--base-refs",type=pathlib.Path,required=True)
    p.add_argument("--refined-batch",type=pathlib.Path)
    p.add_argument("--refined-sources",type=pathlib.Path)
    p.add_argument("--refined-refs",type=pathlib.Path)
    p.add_argument("--core-role",default="peasant_sculpt")
    p.add_argument("--core-lods",type=pathlib.Path)
    p.add_argument("--core-source",type=pathlib.Path)
    p.add_argument("--core-reference",type=pathlib.Path)
    p.add_argument("--output",type=pathlib.Path,required=True)
    args=p.parse_args()
    sources=sorted(args.base_sources.glob("*_sculpt.blend"))
    if not sources: p.error("No base sources")
    if args.refined_batch and not (args.refined_sources and args.refined_refs):p.error("Refined sources/ref GLBs required")
    refined={x.stem for x in args.refined_sources.glob("*_sculpt.blend")} if args.refined_sources else set()
    if args.core_lods and not (args.core_source and args.core_reference):p.error("Core source + reference required")
    summary={"schema":1,"expected_roles":len(sources),"roles":[],"failures":[],
       "policy":"Final source SHA and exact reference GLB, mesh/morph/UV/material/weights, rig parent/sockets/binds, animation clip/timing. Structural validation; no blanket art/Android pass.",
       "lod0_duplicated":False}
    for old in sources:
        tag=old.stem
        version="base"
        src=old;ref=args.base_refs/(tag+".glb");mfile=pick(args.base_batch,tag)
        if tag in refined:
            version="refined";src=args.refined_sources/old.name;ref=args.refined_refs/(tag+".glb");mfile=pick(args.refined_batch,tag)
        if tag==args.core_role and args.core_lods:
            version="core";src=args.core_source;ref=args.core_reference;mfile=args.core_lods/"lod_manifest.json"
        try:
            m=json.loads(mfile.read_text())
            source_hash=sha(src);ref_hash=sha(ref)
            if m["source_sha256"]!=source_hash:raise RuntimeError("LOD source checksum does not match selected art revision")
            existing=m.get("baseline_existing_glb",{})
            if existing and existing["sha256"]!=ref_hash:raise RuntimeError("LOD reference checksum does not match selected art revision")
            r=validate(ref,Policy(min_joints=65,max_joints=100,min_clips=1))
            if not r.ok:raise RuntimeError(f"Reference validation: {r.issues}")
            rig=rig_signature(ref); tiers=[]
            for t in m["tiers"]:
                if t["level"]==0:continue
                f=mfile.parent/t["file"]; expected=t["validation"]["metrics"]["sha256"]
                if sha(f)!=expected:raise RuntimeError("LOD checksum differs from validation")
                v=validate(f,Policy(min_joints=65,max_joints=100,min_clips=r.metrics["clip_count"],max_triangles=t["target_triangles"]))
                if not v.ok:raise RuntimeError(f"LOD{t['level']} validation: {v.issues}")
                if v.metrics["morph_targets"]!=r.metrics["morph_targets"]:raise RuntimeError("Named morphs differ")
                if v.metrics["morph_default_weights"]!=r.metrics["morph_default_weights"]:raise RuntimeError("Preset default morph weights differ")
                if v.metrics["clip_durations_s"].keys()!=r.metrics["clip_durations_s"].keys():raise RuntimeError("Clip names differ")
                if any(abs(v.metrics["clip_durations_s"][k]-r.metrics["clip_durations_s"][k])>.05 for k in r.metrics["clip_durations_s"]):raise RuntimeError("Clip lengths differ")
                rig_check=compare_rigs(rig,rig_signature(f))
                dest=args.output/tag/f.name
                copy_checked(f,dest,expected)
                tiers.append({"level":t["level"],"path":tag+"/"+f.name,"sha256":expected,
                    "triangles":v.metrics["triangles"],"bytes":v.metrics["file_bytes"],"joints":v.metrics["joint_counts"],
                    "morph_targets":v.metrics["morph_target_count"],"clips":v.metrics["clip_count"],
                    "rig_comparison":rig_check,"preset_default_morph_weights_match":True,"animation_transfer":t.get("animation_transfer")})
            if [x["level"] for x in tiers]!=[1,2]:raise RuntimeError("Expected precisely LOD1/2")
            billboard=m.get("billboard",{})
            if billboard.get("available"):
                bf=mfile.parent/billboard["metadata"];bd=json.loads(bf.read_text())
                if bd.get("source_sha256")!=ref_hash:raise RuntimeError("Billboard from inconsistent source art")
                copy_checked(bf,args.output/tag/bf.name,sha(bf))
                pages=[]
                for page in bd["pages"]:
                    file=mfile.parent/page["file"];copy_checked(file,args.output/tag/file.name,page["sha256"])
                    pages.append({"path":tag+"/"+file.name,"sha256":page["sha256"]})
                billboard={"available":True,"metadata":tag+"/"+bf.name,"metadata_sha256":sha(bf),
                    "pages":pages,"frame_count":len(bd["frames"]),"source_sha256":ref_hash}
            else:billboard={"available":False,"reason":"No role-specific rendered atlas assembled"}
            summary["roles"].append({"role":tag,"version":version,"source_sha256":source_hash,"reference_glb":ref.name,
                "reference_sha256":ref_hash,"source_triangles":r.metrics["triangles"],"tiers":tiers,"billboard":billboard,
                "visual_status":m.get("visual_status","NOT_REVIEWED")})
            print(tag,version,"assembled",flush=True)
        except (RuntimeError,ValueError,KeyError,OSError,IndexError,TypeError) as e:
            summary["failures"].append({"role":tag,"version":version,"error":str(e)})
            print(tag,version,"FAILED",str(e),flush=True)
    summary["validated_roles"]=len(summary["roles"])
    summary["validated_lods"]=sum(len(r["tiers"]) for r in summary["roles"])
    summary["complete"]=not summary["failures"] and summary["validated_roles"]==summary["expected_roles"]
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/"final_lod_manifest.json").write_text(json.dumps(summary,indent=2)+"\n")
    return 0 if summary["complete"] else 1
if __name__=="__main__":raise SystemExit(main())
