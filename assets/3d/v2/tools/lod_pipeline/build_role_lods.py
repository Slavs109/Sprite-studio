#!/usr/bin/env python3
"""Bounded batch LOD1/LOD2 generation for modular citizen professions/presets.

Uses editable Blender art and existing reference GLBs, avoiding duplicate LOD0.
Each role's original checksum, exported SHA256s, geometry, skin/morph/clip/rig
comparison and exact failures tracked in an atomic batch manifest.
"""
from __future__ import annotations
import argparse
import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"tests"))
from validate_glb import GLB,Policy,validate

def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()

def atomic_json(path,doc):
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(doc,indent=2)+"\n")
    temp.replace(path)

def work(args,src):
    tag=src.stem; ref=args.reference_glbs/(tag+".glb")
    started=time.monotonic()
    output=args.output/tag
    output.mkdir(parents=True,exist_ok=True)
    record={"role":tag,"source_blend":src.name,"status":"failed","source_sha256":sha(src),
            "visual_status":"NOT_REVIEWED","output":tag}
    log=output/"build.log"
    try:
        if not ref.is_file():raise RuntimeError("Missing corresponding authored reference GLB")
        record["reference_glb"]=ref.name
        record["reference_sha256"]=sha(ref)
        existing=output/"lod_manifest.json"
        if args.resume and existing.is_file():
            m=json.loads(existing.read_text())
            if (m.get("source_sha256")==record["source_sha256"] and
                m.get("baseline_existing_glb",{}).get("sha256")==record["reference_sha256"] and
                [t["level"] for t in m.get("tiers",[])]==[1,2] and
                [t["target_triangles"] for t in m["tiers"]]==[args.lod1_triangles,args.lod2_triangles] and
                all((output/t["file"]).is_file() and sha(output/t["file"])==t["validation"]["metrics"]["sha256"] for t in m["tiers"])):
                record["status"]="verified_existing";record["tiers"]=simplify(m)
                return record
        verdict=validate(ref,Policy(min_joints=65,max_joints=100,min_clips=1))
        if not verdict.ok:raise RuntimeError("Reference validation: "+str(verdict.issues))
        source_clips=verdict.metrics["clip_count"]
        with tempfile.TemporaryDirectory(prefix="blender-cache-") as tmp:
            home=pathlib.Path(tmp)
            for d in ("cache","config","data"): (home/d).mkdir()
            env=dict(os.environ,HOME=str(home),XDG_CACHE_HOME=str(home/"cache"),
                     XDG_CONFIG_HOME=str(home/"config"),XDG_DATA_HOME=str(home/"data"))
            cmd=[args.blender,"-b","--factory-startup","-t",str(args.threads),
                 "--python-exit-code","1","--python",str(HERE/"build_lods.py"),"--",str(src),
                 "--output",str(output),"--reference-glb",str(ref),"--skip-lod0","--min-clips",str(source_clips),
                 "--lod1-triangles",str(args.lod1_triangles),"--lod2-triangles",str(args.lod2_triangles)]
            with log.open("w") as f:
                result=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,
                                      timeout=args.timeout_s)
            if result.returncode!=0:
                tail="\n".join(log.read_text(errors="replace").splitlines()[-22:])
                raise RuntimeError(f"Blender exited {result.returncode}: {tail}")
        m=json.loads(existing.read_text())
        if [t["level"] for t in m["tiers"]]!=[1,2]:raise RuntimeError("Unexpected tier manifest")
        for t in m["tiers"]:
            lod_file=output/t["file"]
            if not lod_file.is_file() or sha(lod_file)!=t["validation"]["metrics"]["sha256"]:
                raise RuntimeError(f"Output checksum mismatch: {t['file']}")
        record["status"]="validated";record["tiers"]=simplify(m)
    except (RuntimeError,TimeoutError,subprocess.TimeoutExpired,ValueError,OSError,KeyError) as e:
        record["error"]=str(e)
    record["elapsed_seconds"]=round(time.monotonic()-started,3)
    return record

def simplify(m):
    return [{"level":t["level"],"file":t["file"],"triangles":t["actual_triangles"],
              "target_triangles":t["target_triangles"],"bytes":t["file_bytes"],
              "sha256":t["validation"]["metrics"]["sha256"],"joint_counts":t["validation"]["metrics"]["joint_counts"],
              "clip_count":t["validation"]["metrics"]["clip_count"],
              "morph_targets":t["validation"]["metrics"]["morph_target_count"],
              "rig_comparison":t.get("rig_comparison"),"animation_transfer":t.get("animation_transfer")}
            for t in m["tiers"]]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source_dir",type=pathlib.Path)
    p.add_argument("--reference-glbs",required=True,type=pathlib.Path)
    p.add_argument("--output",required=True,type=pathlib.Path)
    p.add_argument("--lod1-triangles",type=int,default=7500)
    p.add_argument("--lod2-triangles",type=int,default=2200)
    p.add_argument("--workers",type=int,default=2)
    p.add_argument("--threads",type=int,default=2)
    p.add_argument("--timeout-s",type=int,default=180)
    p.add_argument("--blender",default="blender")
    p.add_argument("--resume",action="store_true")
    p.add_argument("--include",default=".*",help="Regex applied to source file stem")
    args=p.parse_args()
    if not 1<=args.workers<=4 or not 1<=args.threads<=4 or not 0<args.lod2_triangles<args.lod1_triangles:
        p.error("workers/threads must be in 1..4 and LOD2 < LOD1")
    args.source_dir=args.source_dir.resolve(strict=True); args.reference_glbs=args.reference_glbs.resolve(strict=True)
    args.output=args.output.resolve();args.output.mkdir(parents=True,exist_ok=True)
    regex=re.compile(args.include)
    files=[f for f in args.source_dir.glob("*_sculpt.blend") if regex.search(f.stem)]
    files.sort(key=lambda f:(f.stem.startswith("citizen_"),f.stem!="peasant_sculpt",f.stem))
    if not files:p.error("No matching *_sculpt.blend source files")
    runs={}
    batch={"schema":1,"source_count":len(files),"selected_sources":[p.name for p in files],
           "budget":{"lod1":args.lod1_triangles,"lod2":args.lod2_triangles},"workers":args.workers,
           "threads_per_worker":args.threads,"lod0_duplicates":False,
           "status":"running","roles":[],"scope":"Structural, morph, material, skin, source rig/animation continuity QA. Not complete visual/Android review."}
    manifest=args.output/"batch_lod_manifest.json"
    atomic_json(manifest,batch)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        fs={pool.submit(work,args,f):f for f in files}
        for job in concurrent.futures.as_completed(fs):
            record=job.result();runs[record["role"]]=record
            batch["roles"]=[runs[f.stem] for f in files if f.stem in runs]
            batch["completed_count"]=sum(r["status"] in ("validated","verified_existing") for r in runs.values())
            batch["failed_count"]=sum(r["status"]=="failed" for r in runs.values())
            atomic_json(manifest,batch)
            print(record["role"],record["status"],len(runs),"/",len(files),flush=True)
    batch["status"]="complete" if batch["failed_count"]==0 else "partial_failure"
    atomic_json(manifest,batch)
    return 0 if batch["status"]=="complete" else 1
if __name__=="__main__":raise SystemExit(main())
