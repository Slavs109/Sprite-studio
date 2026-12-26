#!/usr/bin/env python3
"""Materialize an isolated runnable Godot workshop, never duplicate models in the repo.

Example:
  python prepare_preview.py --destination /tmp/tiny-citizen-preview \
     --models ../glb --shared-dir ../../animations/glb --motion-manifest ../../animations/motion_manifest.json

Open the generated project.godot in Godot 4 or run godot --path DEST. All role scenes
and resource definitions are specific to this generated project.
"""
from pathlib import Path
import argparse,json,shutil,subprocess,sys
HERE=Path(__file__).resolve().parent
def copy_safe(source,target):
    if target.exists() and target.read_bytes()!=source.read_bytes():
        raise FileExistsError(f"Refusing to overwrite different preview file: {target}")
    if not target.exists():
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--destination",required=True,type=Path)
    p.add_argument("--models",required=True,type=Path)
    p.add_argument("--shared",action="append",type=Path,default=[])
    p.add_argument("--shared-dir",type=Path)
    p.add_argument("--motion-manifest",type=Path)
    p.add_argument("--lod-dir",type=Path)
    p.add_argument("--billboard-dir",type=Path)
    p.add_argument("--replace-definitions",action="store_true")
    a=p.parse_args()
    target=a.destination.resolve()
    if target.is_relative_to(HERE.parents[4]):
        raise ValueError("Select an isolated preview directory outside the repository")
    target.mkdir(parents=True,exist_ok=True)
    copy_safe(HERE/"project.godot",target/"project.godot")
    for directory in ("preview","tests"):
        for source in (HERE/directory).rglob("*"):
            if source.is_file() and not source.name.endswith(".pyc"):
                copy_safe(source,target/source.relative_to(HERE))
    argv=[sys.executable,str(HERE/"generate_definitions.py"),"--project",str(target),"--models",str(a.models),"--copy-models","--install-addon"]
    if a.replace_definitions:argv.append("--replace-definitions")
    sources=list(a.shared)
    if a.shared_dir:sources.extend(sorted(a.shared_dir.glob("*.glb")))
    for path in sources:argv.extend(["--shared",str(path)])
    for value,flag in [(a.motion_manifest,"--motion-manifest"),(a.lod_dir,"--lod-dir"),(a.billboard_dir,"--billboard-dir")]:
        if value:argv.extend([flag,str(value)])
    subprocess.run(argv,check=True)
    config={"models":"res://models/tiny_citizens","shared":["res://models/tiny_citizens/motions/"+s.name for s in sources],
            "manifest":"res://models/tiny_citizens/"+a.motion_manifest.name if a.motion_manifest else ""}
    config_path=target/"preview_config.json"
    text=json.dumps(config,indent=2)+"\n"
    if config_path.exists() and config_path.read_text()!=text and not a.replace_definitions:
        raise FileExistsError("Preview config differs; use --replace-definitions explicitly")
    config_path.write_text(text)
    print("Prepared actual models, animation categories, role scenes, and workshop:",target)
    print(f"Start: godot --editor --path {target} --import   # wait for import, then run F6/F5")
if __name__=="__main__":main()
