#!/usr/bin/env python3
"""Generate real Godot PackedScenes and resource definitions for the exported GLBs.

Run against a Godot project; no network or third-party dependencies. Models already
inside that project are referenced in place. --copy-models copies external files
under models/tiny_citizens. Existing files are never silently overwritten.
"""
from __future__ import annotations
import argparse, json, math, re, shutil, struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLE_FALLBACKS = {"fisher":"fisherman", "citizen_female":"peasant", "citizen_child":"peasant",
                  "citizen_teen":"peasant", "citizen_elder":"peasant", "citizen_slim":"peasant",
                  "citizen_heavy":"peasant", "citizen_stocky":"peasant"}

def glb_json(path: Path) -> dict:
    with path.open("rb") as f:
        header = f.read(20)
        magic, version, _, size, chunk = struct.unpack("<4sIIII", header)
        if magic != b"glTF" or version != 2 or chunk != 0x4E4F534A:
            raise ValueError(f"Invalid GLB: {path}")
        return json.loads(f.read(size))

def mat_mul(a,b):
    return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def local_matrix(node: dict):
    if "matrix" in node:
        flat=node["matrix"]
        return [[flat[j*4+i] for j in range(4)] for i in range(4)]
    x,y,z,w=node.get("rotation",[0,0,0,1]); sx,sy,sz=node.get("scale",[1,1,1])
    tx,ty,tz=node.get("translation",[0,0,0])
    return [[(1-2*y*y-2*z*z)*sx, (2*x*y-2*z*w)*sy, (2*x*z+2*y*w)*sz,tx],
            [(2*x*y+2*z*w)*sx,(1-2*x*x-2*z*z)*sy,(2*y*z-2*x*w)*sz,ty],
            [(2*x*z-2*y*w)*sx,(2*y*z+2*x*w)*sy,(1-2*x*x-2*y*y)*sz,tz],
            [0,0,0,1]]

def dimensions(data:dict):
    nodes=data["nodes"]; root_nodes=data["scenes"][data.get("scene",0)]["nodes"]
    points=[]
    identity=[[float(i==j) for j in range(4)] for i in range(4)]
    def visit(index,parent):
        node=nodes[index]; global_matrix=mat_mul(parent,local_matrix(node))
        if "mesh" in node and not any(tag in node.get("name","").lower() for tag in ("gear","headwear","tool","weapon")):
            for prim in data["meshes"][node["mesh"]]["primitives"]:
                a=data["accessors"][prim["attributes"]["POSITION"]]
                mn,mx=a.get("min"),a.get("max")
                if mn and mx:
                    for x in [mn[0],mx[0]]:
                        for y in [mn[1],mx[1]]:
                            for z in [mn[2],mx[2]]:
                                p=[x,y,z,1]
                                points.append([sum(global_matrix[i][k]*p[k] for k in range(4)) for i in range(3)])
        for child in node.get("children",[]): visit(child,global_matrix)
    for index in root_nodes:visit(index,identity)
    if not points:return 1.7,.35
    extents=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
    # Ignore held tools and wide skirts for pathing: approximate width from proportional height.
    height=max(.5,min(3.2,extents[1]))
    radius=max(.18,min(.45,height*.19))
    return height,radius

def write_safe(path:Path, text:str, replace:bool):
    if path.exists() and path.read_text(encoding="utf-8") != text and not replace:
        raise FileExistsError(f"Existing generated file differs; use --replace-definitions explicitly: {path}")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(text,encoding="utf-8",newline="\n")

def ensure_asset(source:Path, project:Path, copy:bool, folder:Path):
    source=source.resolve(strict=True)
    if source.is_relative_to(project):return source
    if not copy: raise ValueError(f"{source} is outside project. Use --copy-models.")
    target=folder/source.name
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists() and target.read_bytes()!=source.read_bytes():
        raise FileExistsError(f"Asset differs at {target}; refusing to replace")
    if not target.exists():shutil.copy2(source,target)
    return target

def res(path,project):return "res://"+path.relative_to(project).as_posix()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project",required=True,type=Path)
    ap.add_argument("--models",required=True,type=Path)
    ap.add_argument("--shared",type=Path,action="append",default=[],help="Compatible GLB animation library; repeat for each category")
    ap.add_argument("--shared-dir",type=Path,help="Directory of compatible animation category GLBs")
    ap.add_argument("--motion-manifest",type=Path)
    ap.add_argument("--lod-dir",type=Path,help="Optional matching <role>_lod1/2.glb and <role>_lod3.json")
    ap.add_argument("--billboard-dir",type=Path,help="Optional directory of normalized LOD3 JSONs and sprite atlas pages")
    ap.add_argument("--copy-models",action="store_true")
    ap.add_argument("--install-addon",action="store_true")
    ap.add_argument("--replace-definitions",action="store_true")
    args=ap.parse_args()
    project=args.project.resolve()
    if not (project/"project.godot").is_file():
        raise ValueError("Target must be a Godot project")
    addon=project/"addons/tiny_citizen"
    if args.install_addon and addon.resolve()!=(HERE/"addons/tiny_citizen").resolve():
        for path in (HERE/"addons/tiny_citizen").glob("*"):
            if path.is_file():
                target=addon/path.name
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.exists() and target.read_bytes()!=path.read_bytes():
                    raise FileExistsError(f"Addon file differs: {target}")
                if not target.exists():shutil.copy2(path,target)
    if not (addon/"citizen.tscn").is_file():
        raise ValueError("Missing runtime addon; use --install-addon or copy addons/tiny_citizen")
    models=args.models.resolve()
    target_models=project/"models/tiny_citizens"
    sources=list(args.shared)
    if args.shared_dir:sources.extend(sorted(args.shared_dir.glob("*.glb")))
    shared=[ensure_asset(path,project,args.copy_models,target_models/"motions") for path in sources]
    original_sources={path.resolve() for path in sources}
    manifest=ensure_asset(args.motion_manifest,project,args.copy_models,target_models) if args.motion_manifest else None
    definitions=project/"citizens/definitions"
    scenes=project/"citizens/scenes"
    count=0
    for source in sorted(models.glob("*.glb")):
        if source.resolve() in original_sources:continue
        if "motion_library" in source.name or re.search(r"_lod[012]$",source.stem):continue
        model_id=source.stem.removesuffix("_sculpt")
        if not re.fullmatch(r"[a-zA-Z0-9_]+",model_id):
            raise ValueError(f"Unsupported character identifier {model_id}")
        role=ROLE_FALLBACKS.get(model_id,model_id)
        data=glb_json(source)
        if not data.get("skins"):raise ValueError(f"Not a skinned citizen: {source}")
        height,radius=dimensions(data)
        occupied="work" if any(a.get("name")=="work" for a in data.get("animations",[])) else "idle"
        target=ensure_asset(source,project,args.copy_models,target_models)
        references=[('Script','res://addons/tiny_citizen/citizen_definition.gd','1'),
                    ('PackedScene',res(target,project),'model')]
        lod_props=[]
        extra=[]
        if shared:
            names=[]
            for index,path in enumerate(shared):
                ident=f"shared_{index}"
                names.append(f'ExtResource("{ident}")')
                references.append(('PackedScene',res(path,project),ident))
            extra.append('animation_source_scenes = Array[PackedScene](['+', '.join(names)+'])')
        if manifest:
            extra.append('motion_manifest_path = '+json.dumps(res(manifest,project)))
        if args.lod_dir:
            for level in (1,2):
                candidates=[args.lod_dir/f"{model_id}_lod{level}.glb",args.lod_dir/f"{model_id}_sculpt_lod{level}.glb"]
                candidate=next((p for p in candidates if p.is_file()),None)
                if candidate is not None:
                    path=ensure_asset(candidate,project,args.copy_models,target_models/"lod")
                    references.append(('PackedScene',res(path,project),f'lod{level}'))
                    lod_props.append(f'lod{level}_scene = ExtResource("lod{level}")')
        atlas_dirs=[path for path in (args.billboard_dir,args.lod_dir) if path is not None]
        atlas=next((d/n for d in atlas_dirs for n in (f"{model_id}_lod3.json",f"{model_id}_sculpt_lod3.json") if (d/n).is_file()),None)
        if atlas is not None:
            # Keep pages beside metadata; normalize project relocation before scene import.
            atlas_path=ensure_asset(atlas,project,args.copy_models,target_models/"lod")
            metadata=json.loads(atlas.read_text())
            for page in metadata["pages"]:
                ensure_asset(atlas.parent/page["file"],project,args.copy_models,atlas_path.parent)
            lod_props.append('billboard_metadata_path = '+json.dumps(res(atlas_path,project)))
            if "pixels_per_world_unit" in metadata:
                lod_props.append(f'billboard_pixels_per_world_unit = {float(metadata["pixels_per_world_unit"]):.6f}')
        defpath=definitions/f"{model_id}.tres"
        lines=[f'[gd_resource type="Resource" script_class="TinyCitizenDefinition" load_steps={len(references)+1} format=3]']
        lines.extend(f'[ext_resource type="{kind}" path="{url}" id="{ident}"]' for kind,url,ident in references)
        lines.extend(['[resource]','script = ExtResource("1")',
                      'character_scene = ExtResource("model")',f'profession = &"{role}"',
                      f'occupation_clip = &"{occupied}"',f'height = {height:.5f}',f'radius = {radius:.5f}'])
        lines.extend(extra+lod_props)
        write_safe(defpath,"\n".join(lines)+"\n",args.replace_definitions)
        scene_text=f'''[gd_scene load_steps=3 format=3]
[ext_resource type="PackedScene" path="res://addons/tiny_citizen/citizen.tscn" id="1"]
[ext_resource type="Resource" path="{res(defpath,project)}" id="2"]
[node name="{model_id.title().replace('_','')}" instance=ExtResource("1")]
definition = ExtResource("2")
'''
        write_safe(scenes/f"{model_id}.tscn",scene_text,args.replace_definitions)
        count+=1
    if not count:raise ValueError("No citizen GLBs found")
    print(f"Generated {count} reusable Godot character scenes and definitions in {scenes}")
if __name__=="__main__":main()
