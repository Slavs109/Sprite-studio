#!/usr/bin/env python3
"""Blender CLI: build independently validated citizen LOD GLBs from a .blend or .glb.

blender -b --factory-startup --python-exit-code 1 --python this.py -- SOURCE --output DIR

Decimation is a geometric starting point, not automatic visual approval. LOD0
preserves source meshes; LOD1/2 each start from the same original. All retained
vertex groups are checked and normalized exclusively against deform bones.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import math
import pathlib
import re
import shutil
import struct
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "tests"))
from validate_glb import GLB, Policy, validate


def mesh_triangles(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def bound_armatures(obj):
    rigs = [m.object for m in obj.modifiers if m.type == "ARMATURE" and m.object and m.object.type == "ARMATURE"]
    if obj.parent and obj.parent.type == "ARMATURE" and obj.parent not in rigs:
        rigs.append(obj.parent)
    return rigs


def load_source(path):
    if path.suffix.lower() == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path))
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH" and bound_armatures(o)]
    if not meshes:
        raise RuntimeError("No skinned meshes in active source scene")
    rigs = set(rig for mesh in meshes for rig in bound_armatures(mesh))
    for mesh in meshes:
        if len(bound_armatures(mesh)) != 1:
            raise RuntimeError(f"{mesh.name}: expected exactly one armature")
        mesh.hide_set(False)
        mesh.hide_viewport = False
    for rig in rigs:
        rig.hide_set(False)
        rig.hide_viewport = False
    return sorted(meshes, key=lambda o: o.name), sorted(rigs, key=lambda o: o.name)


def set_active(obj):
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def ensure_uv(obj, allow_generate):
    mesh = obj.data
    if mesh.uv_layers:
        layer = mesh.uv_layers.active
        uv = {tuple(x.uv) for x in layer.data}
        if len(uv) >= 3:
            return "preserved"
        raise RuntimeError(f"{obj.name}: collapsed UV map, repair source artwork")
    textured = False
    for slot in obj.material_slots:
        mat = slot.material
        if mat and mat.use_nodes:
            if any(n.type == "TEX_IMAGE" and n.image for n in mat.node_tree.nodes):
                textured = True
    if not allow_generate:
        raise RuntimeError(f"{obj.name}: no UV map; supply authored UVs or explicit --generate-missing-uv for vertex-colored source")
    if textured:
        raise RuntimeError(f"{obj.name}: textured material has no UVs; automatic unwrap would invalidate texture placement")
    set_active(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.015)
    bpy.ops.object.mode_set(mode="OBJECT")
    if not mesh.uv_layers or len({tuple(x.uv) for x in mesh.uv_layers.active.data}) < 3:
        raise RuntimeError(f"{obj.name}: automatic UV generation failed")
    return "generated_legacy_vertex_color"


def normalize_weights(obj):
    rig = bound_armatures(obj)[0]
    bone_names = {b.name for b in rig.data.bones if b.use_deform}
    groups = {g.index: g for g in obj.vertex_groups if g.name in bone_names}
    if not groups:
        raise RuntimeError(f"{obj.name}: no deform vertex groups")
    vertices = len(obj.data.vertices)
    worst_before = 0.
    changed = 0
    for v in obj.data.vertices:
        original = [(g.group, float(g.weight)) for g in v.groups if g.group in groups and g.weight > 0.000001]
        summed = sum(w for _, w in original)
        worst_before = max(worst_before, abs(summed - 1.))
        if summed <= 0.000001:
            raise RuntimeError(f"{obj.name}: unweighted vertex {v.index}; cannot invent bone without art review")
        # Runtime mobile cap: strongest four deform influences, deterministically
        # renormalized. Control-only/non-deform groups may remain for authoring
        # but Blender's deformation exporter ignores them.
        original.sort(key=lambda p: (-p[1], p[0]))
        chosen = original[:4]
        total = sum(w for _, w in chosen)
        if abs(summed - 1.) > 0.000001 or len(original) > 4:
            changed += 1
        chosen_ids = set(x for x, _ in chosen)
        for ix, _ in original:
            if ix not in chosen_ids:
                groups[ix].remove([v.index])
        for ix, w in chosen:
            groups[ix].add([v.index], w / total, "REPLACE")
    return {"vertices": vertices, "renormalized": changed, "max_weight_sum_error_before": round(worst_before, 7)}


def allocate_budget(meshes, target, detail_pattern):
    weights = []
    counts = [mesh_triangles(m) for m in meshes]
    for m, count in zip(meshes, counts):
        # Protect fine facial/hair silhouettes and separate small props. Each
        # mesh keeps at least 16 triangles where possible.
        w = 1.8 if re.search(detail_pattern, m.name, re.I) else 1.
        weights.append(count * w)
    floors = [min(x, 16) for x in counts]
    if target < sum(floors):
        raise RuntimeError(f"LOD budget {target} too small for {len(meshes)} independent pieces")
    allocations = floors[:]
    remaining = target - sum(floors)
    while remaining > 0:
        active = [i for i, n in enumerate(counts) if allocations[i] < n]
        if not active:
            break
        total = sum(weights[i] for i in active)
        proposals = {i: min(counts[i] - allocations[i], max(1, int(remaining * weights[i] / total)))
                     for i in active}
        for i in sorted(active, key=lambda n: (-weights[n], n)):
            add = min(remaining, proposals[i])
            allocations[i] += add
            remaining -= add
            if remaining == 0:
                break
    return dict(zip([m.name for m in meshes], allocations))


def capture_morphs(obj):
    keys=obj.data.shape_keys
    if not keys or len(keys.key_blocks)<=1:return None
    ad=keys.animation_data
    # Do not silently discard an authored driver or NLA graph. The 3D runtime
    # uses named shape keys, but a complex authoring animation graph requires
    # topology-aware conversion/review before LOD decimation.
    if ad and (len(ad.drivers) or len(ad.nla_tracks)):
        raise RuntimeError(f"{obj.name}: complex driver/NLA morph graph requires explicit topology-authored LOD or opt-in distant shape removal")
    if not keys.use_relative:
        raise RuntimeError(f"{obj.name}: absolute-time shape keys require an authored LOD")
    obj.data.calc_loop_triangles()
    base=[v.co.copy() for v in keys.key_blocks[0].data]
    triangles=[tuple(t.vertices) for t in obj.data.loop_triangles]
    tree=BVHTree.FromPolygons(base,triangles,all_triangles=True)
    snapshots=[]
    for k in list(keys.key_blocks)[1:]:
        snapshots.append({"name":k.name,"relative":k.relative_key.name,"slider_min":k.slider_min,
                         "slider_max":k.slider_max,"value":k.value,"vertex_group":k.vertex_group,
                         "interpolation":k.interpolation,"mute":k.mute,
                         "delta":[v.co-base[i] for i,v in enumerate(k.data)]})
    mins=[min(v[x] for v in base) for x in range(3)]
    maxs=[max(v[x] for v in base) for x in range(3)]
    extent=(Vector(maxs)-Vector(mins)).length
    return {"base":base,"triangles":triangles,"tree":tree,"keys":snapshots,
            "basis_name":keys.key_blocks[0].name,"extent":extent,"action":ad.action if ad else None}


def barycentric_weights(p,a,b,c):
    u=b-a; v=c-a; w=p-a
    d00=u.dot(u); d01=u.dot(v); d11=v.dot(v); d20=w.dot(u); d21=w.dot(v)
    denom=d00*d11-d01*d01
    if abs(denom)<1e-18:
        # Degenerate tiny triangle: nearest of the source corner coordinates.
        j=min(range(3),key=lambda i:(p-(a,b,c)[i]).length_squared)
        return tuple(1. if i==j else 0. for i in range(3))
    b_weight=(d11*d20-d01*d21)/denom
    c_weight=(d00*d21-d01*d20)/denom
    raw=[max(0.,min(1.,x)) for x in (1-b_weight-c_weight,b_weight,c_weight)]
    total=sum(raw)
    return tuple(x/total for x in raw)


def reconstruct_morphs(obj,snapshot):
    if snapshot is None:return {"transferred":[],"max_projection_distance":0.}
    projections=[]; dist=[]
    base=snapshot["base"]
    tri=snapshot["triangles"]
    for vert in obj.data.vertices:
        loc,_,i,d=snapshot["tree"].find_nearest(vert.co)
        if i is None:raise RuntimeError(f"{obj.name}: unable to project LOD morph vertex")
        ii=tri[i]
        weights=barycentric_weights(loc,*[base[j] for j in ii])
        projections.append((ii,weights));dist.append(float(d))
    maxdist=max(dist,default=0.)
    extent=max(snapshot["extent"],1e-9)
    if maxdist>.15*extent:
        raise RuntimeError(f"{obj.name}: LOD morph projection distance {maxdist:.5f} exceeds 15% source mesh extent")
    obj.shape_key_add(name=snapshot["basis_name"],from_mix=False)
    keys={}
    for src in snapshot["keys"]:
        key=obj.shape_key_add(name=src["name"],from_mix=False);keys[src["name"]]=key
        key.slider_min=src["slider_min"];key.slider_max=src["slider_max"]
        key.vertex_group=src["vertex_group"];key.interpolation=src["interpolation"]
        key.mute=src["mute"]
        for i,(ii,weights) in enumerate(projections):
            delta=sum((src["delta"][j]*w for j,w in zip(ii,weights)),Vector((0,0,0)))
            key.data[i].co=obj.data.vertices[i].co+delta
    for src in snapshot["keys"]:
        key=keys[src["name"]];key.relative_key=keys.get(src["relative"],obj.data.shape_keys.key_blocks[0]);key.value=src["value"]
    if snapshot["action"] is not None:
        obj.data.shape_keys.animation_data_create()
        obj.data.shape_keys.animation_data.action=snapshot["action"]
    return {"transferred":list(keys),"max_projection_distance":round(maxdist,7),
            "mean_projection_distance":round(sum(dist)/max(1,len(dist)),7),
            "projection_fraction_of_source_extent":round(maxdist/extent,7),
            "method":"Nearest original basis triangle + barycentric interpolation of shape displacement; visual/morph range review still required."}


def decimate(obj, target, allow_drop_shape_keys):
    before = mesh_triangles(obj)
    if before <= target:
        return {"before": before, "after": before, "morph_targets_removed": [],"morph_transfer":None}
    dropped = []
    morphs=None
    if obj.data.shape_keys and len(obj.data.shape_keys.key_blocks) > 1:
        names=[k.name for k in obj.data.shape_keys.key_blocks if k.name!="Basis"]
        if allow_drop_shape_keys:
            dropped=names
        else:
            morphs=capture_morphs(obj)
        obj.data.shape_keys.animation_data_clear()
        for key in obj.data.shape_keys.key_blocks:
            key.value=0.
        obj.shape_key_clear()
    set_active(obj)
    # Keep original armature, material assignments, UVs and per-vertex groups.
    # Do NOT evaluate/apply the armature itself.
    mod = obj.modifiers.new("citizen_lod_collapse", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = min(1., target / before)
    mod.use_collapse_triangulate = True
    # Move to top to avoid baking in armature/other earlier modifiers.
    while obj.modifiers[0] != mod:
        bpy.ops.object.modifier_move_up(modifier=mod.name)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Collapse can leave malformed duplicate polygon records: validate before
    # morph reconstruction and skin-weight repair.
    repaired = obj.data.validate(verbose=False, clean_customdata=False)
    obj.data.update()
    after = mesh_triangles(obj)
    if after <= 0 or after > before:
        raise RuntimeError(f"{obj.name}: unusable decimation {before} -> {after}")
    transfer=reconstruct_morphs(obj,morphs) if morphs else None
    return {"before": before, "after": after, "morph_targets_removed": dropped,
            "morph_transfer":transfer,"mesh_validate_repaired":bool(repaired)}



def export(path, meshes, rigs, *, include_animations, animation_mode):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in (meshes + rigs):
        ob.select_set(True)
    bpy.context.view_layer.objects.active = rigs[0]
    # Preserve Blender NLA track names or named actions as selected by caller.
    # Explicitly export only selected meshes/armature, not preview stage/camera.
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True,
                              export_skins=True, export_influence_nb=4,
                              export_all_influences=False, export_animations=include_animations,
                              export_animation_mode=animation_mode,
                              export_def_bones=False, export_leaf_bone=False,
                              export_texcoords=True, export_normals=True,
                              export_morph=True, export_morph_animation=True,
                              export_materials="EXPORT", export_image_format="AUTO",
                              export_extra_animations=False,
                              export_extras=True, export_apply=False)


def billboard_metadata(metadata_path, output, frameset_id, expected_source_sha=None):
    """Adapt rendered Sprite Studio multi-page atlases for distant Sprite3D."""
    if metadata_path is None:
        return {"available": False, "reason": "No validated 2D atlas supplied",
                "contract": {"texture": "PNG with transparency", "metadata": "direction/clip/frame timing + pixel pivot",
                             "runtime": "Sprite3D billboard with atlas sub-rect; replace distant skinned mesh"}}
    meta = json.loads(metadata_path.read_text())
    source_sha=meta.get("source_sha256")
    if expected_source_sha and source_sha!=expected_source_sha:
        raise RuntimeError("Billboard source art checksum differs from expected source GLB")
    frames = meta.get("frames")
    if not isinstance(frames, list) or not frames:
        raise RuntimeError("Billboard frame metadata must contain non-empty frames array")
    image = meta.get("image") or meta.get("texture") or meta.get("atlas")
    if isinstance(image, dict):
        image = image.get("image") or image.get("file") or image.get("path")
    pages = meta.get("pages") or [{"file": image}]
    if not isinstance(pages, list) or not pages:
        raise RuntimeError("Billboard metadata missing image/texture/atlas pages")
    out_pages = []
    source_page_indices = {}
    for page_ix,page in enumerate(pages):
        page_file=page.get("file") or page.get("image") or page.get("path")
        if not isinstance(page_file,str):
            raise RuntimeError("Billboard page missing PNG path")
        source_page_indices[page_file]=page_ix
        source_page_indices[pathlib.Path(page_file).name]=page_ix
        p = (metadata_path.parent / page_file).resolve()
        if not p.is_file() or p.suffix.lower() != ".png":
            raise RuntimeError("Billboard requires actual PNG atlas")
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        if page.get("sha256") and page["sha256"] != digest:
            raise RuntimeError(f"Billboard page {page_ix}: source checksum mismatch")
        img = bpy.data.images.load(str(p), check_existing=False)
        width,height=list(img.size)
        try:
            # Numpy buffer avoids a gigantic temporary Python float tuple for
            # a production atlas. Require actual visible and transparent pixels.
            import numpy as np
            arr=np.empty(width*height*4,dtype=np.float32)
            img.pixels.foreach_get(arr)
            alpha=arr[3::4]
            if not np.any(alpha<.05) or not np.any(alpha>.95):
                raise RuntimeError("Billboard image has no transparent or no visible opaque pixels")
        finally:
            bpy.data.images.remove(img)
        name=f"{frameset_id}_lod3_{page_ix:02d}.png"
        shutil.copy2(p,output/name)
        out_pages.append({"file":name,"size":[width,height],"sha256":digest})
    normalized = []
    for f in frames:
        pg=f.get("page",0)
        pi=source_page_indices.get(pg,-1) if isinstance(pg,str) and not pg.isdecimal() else int(pg)
        if not 0<=pi<len(out_pages):
            raise RuntimeError("Billboard frame references nonexistent page")
        width,height=out_pages[pi]["size"]
        rect = f.get("rect_px") or f.get("rect") or f.get("frame") or f
        if isinstance(rect, dict):
            rect = [rect.get("x"), rect.get("y"), rect.get("w", rect.get("width")), rect.get("h", rect.get("height"))]
        if not isinstance(rect, (list, tuple)) or len(rect) != 4 or not all(isinstance(x, (int, float)) for x in rect):
            raise RuntimeError("Billboard frame requires [x,y,w,h] or rectangle dict")
        x, y, w, h = map(int, rect)
        if min(x, y) < 0 or min(w, h) <= 0 or x+w > width or y+h > height:
            raise RuntimeError("Billboard frame outside atlas bounds")
        pivot = f.get("pivot_px") or f.get("pivot") or meta.get("pivot") or [w*.5, h*.9]
        if isinstance(pivot, dict):
            pivot = [pivot.get("x"), pivot.get("y")]
        seconds = f.get("display_duration_seconds",f.get("duration_s", f.get("duration", 1/12)))
        if "duration_ms" in f:
            seconds = float(f["duration_ms"])/1000.
        if not isinstance(pivot, (list, tuple)) or len(pivot) != 2 or not all(isinstance(q, (int,float)) for q in pivot):
            raise RuntimeError("Billboard invalid pivot")
        if not isinstance(seconds, (int,float)) or seconds < 0:
            raise RuntimeError("Billboard invalid frame duration")
        normalized.append({"page":pi,"index":int(f.get("index",len(normalized))), "rect": [x,y,w,h],
                           "pivot": list(pivot), "duration_s": seconds,
                           "clip": f.get("clip",f.get("animation",meta.get("clip","idle"))),
                           "direction": f.get("direction", "front")})
    normalized_path = output / f"{frameset_id}_lod3.json"
    scale_world=meta.get("camera",{}).get("ortho_scale_world")
    tile_px=meta.get("size_px")
    pixel_scale=(float(tile_px)/float(scale_world)) if tile_px and scale_world and scale_world>0 else None
    normalized_path.write_text(json.dumps({"schema":1,"pages":out_pages,"frames":normalized,
       "loop":bool(meta.get("loop",True)), "pixels_per_world_unit":pixel_scale,"source_sha256":source_sha}, indent=2)+"\n")
    return {"available":True, "textures":[p["file"] for p in out_pages], "metadata": normalized_path.name,
            "frame_count":len(normalized), "triangles":2, "source_sha256":source_sha}



def rig_signature(path):
    """Name-keyed hierarchy, bind matrices and joint transforms (all sockets are joints)."""
    g=GLB(path); nodes=g.doc["nodes"]
    parent_of={child:pid for pid,n in enumerate(nodes) for child in n.get("children",[])}
    signature={}
    for skin in g.doc.get("skins",[]):
        indices=skin["joints"]; joint_set=set(indices)
        binds=g.array(skin["inverseBindMatrices"]) if "inverseBindMatrices" in skin else [None]*len(indices)
        for ix,bind in zip(indices,binds):
            n=nodes[ix];name=n.get("name")
            if not name or name in signature:raise RuntimeError("Rig comparison requires globally unique named joints")
            par=parent_of.get(ix)
            par_name=nodes[par].get("name") if par in joint_set else None
            signature[name]={"parent":par_name,"translation":n.get("translation",[0.,0.,0.]),
                "rotation":n.get("rotation",[0.,0.,0.,1.]),"scale":n.get("scale",[1.,1.,1.]),
                "matrix":n.get("matrix"),"inverse_bind":bind}
    return signature


def compare_rigs(reference,candidate):
    if reference.keys()!=candidate.keys():raise RuntimeError("LOD rig/socket joint name set differs from source")
    max_error=0.
    for name in reference:
        a,b=reference[name],candidate[name]
        if a["parent"]!=b["parent"]:raise RuntimeError(f"LOD joint parent changed: {name}")
        for prop in ("translation","rotation","scale","matrix","inverse_bind"):
            x,y=a[prop],b[prop]
            if x is None and y is None:continue
            if x is None or y is None or len(x)!=len(y):raise RuntimeError(f"LOD joint {name}: mismatched {prop}")
            err=max(abs(m-n) for m,n in zip(x,y))
            if prop=="rotation":err=min(err,max(abs(m+n) for m,n in zip(x,y)))
            max_error=max(max_error,err)
            if err>0.0001:raise RuntimeError(f"LOD joint {name}: {prop} changed by {err:.8f}")
    return {"joint_count":len(reference),"maximum_transform_inverse_bind_error":max_error,
            "parent_and_socket_names_match":True}


def copy_reference_animation_tracks(source_path,target_path):
    # The geometry has already been independently produced by Blender from the
    # same .blend source. Reuse exact authored animation accessor bytes rather
    # than baking the same 95-joint constraints anew for every distance tier.
    source,target=GLB(source_path),GLB(target_path)
    sd,td=source.doc,target.doc
    if td.get("animations"):raise RuntimeError("Animation reuse expects geometry-only target")
    source_nodes=sd["nodes"];target_nodes=td["nodes"]
    names={}
    for i,n in enumerate(target_nodes):
        name=n.get("name")
        if name:names.setdefault(name,[]).append(i)
    node_ids={}
    animations=copy.deepcopy(sd.get("animations",[]))
    if not animations:raise RuntimeError("Reference GLB has no animations")
    for a in animations:
        if a.get("extensions"):raise RuntimeError("Unknown animation extension requires Blender re-bake")
        for c in a["channels"]:
            target_info=c["target"]
            if "extensions" in c or "extensions" in target_info or "node" not in target_info:raise RuntimeError("Animation pointer extension requires Blender re-bake")
            old=target_info["node"];name=source_nodes[old].get("name")
            candidates=names.get(name,[])
            if len(candidates)!=1:raise RuntimeError(f"Cannot map animated node {name!r} uniquely")
            new=candidates[0];node_ids[old]=new
            if target_info["path"]=="weights":
                sm=sd["meshes"][source_nodes[old]["mesh"]]
                tm=td["meshes"][target_nodes[new]["mesh"]]
                if sm.get("extras",{}).get("targetNames")!=tm.get("extras",{}).get("targetNames"):raise RuntimeError("Cannot copy morph curves across differing shape names")
            target_info["node"]=new
    binary=bytearray(target.binary[:td["buffers"][0]["byteLength"]])
    views=td.setdefault("bufferViews",[]);accessors=td.setdefault("accessors",[])
    view_map={};access_map={}
    def import_view(ix):
        if ix in view_map:return view_map[ix]
        v=copy.deepcopy(sd["bufferViews"][ix])
        if v["buffer"]!=0 or v.get("extensions"):raise RuntimeError("Unsupported animation buffer storage")
        start=v.get("byteOffset",0);length=v["byteLength"]
        while len(binary)%4:binary.append(0)
        v["byteOffset"]=len(binary);binary.extend(source.binary[start:start+length])
        view_map[ix]=len(views);views.append(v)
        return view_map[ix]
    def import_accessor(ix):
        if ix in access_map:return access_map[ix]
        a=copy.deepcopy(sd["accessors"][ix])
        if a.get("extensions"):raise RuntimeError("Unknown animated accessor extension")
        if "bufferView" in a:a["bufferView"]=import_view(a["bufferView"])
        if "sparse" in a:
            for k in ("indices","values"):a["sparse"][k]["bufferView"]=import_view(a["sparse"][k]["bufferView"])
        access_map[ix]=len(accessors);accessors.append(a);return access_map[ix]
    for a in animations:
        for sm in a["samplers"]:
            sm["input"]=import_accessor(sm["input"]);sm["output"]=import_accessor(sm["output"])
    td["animations"]=animations
    td["buffers"][0]["byteLength"]=len(binary)
    while len(binary)%4:binary.append(0)
    raw=json.dumps(td,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    raw+=b" "*((-len(raw))%4)
    length=12+8+len(raw)+8+len(binary)
    data=struct.pack("<4sII",b"glTF",2,length)+struct.pack("<I4s",len(raw),b"JSON")+raw
    data+=struct.pack("<I4s",len(binary),b"BIN\x00")+binary
    target_path.write_bytes(data)
    # Numerical values, sparse indices and timing survive exactly, verified by
    # decoding every copied accessor from the resulting GLB.
    out=GLB(target_path)
    for old,new in access_map.items():
        if source.array(old)!=out.array(new):raise RuntimeError("Reference animation accessor changed")
    return {"method":"Exact source glTF animation accessor bytes copied; target node IDs remapped by unique name",
      "reference_sha256":source.sha256,"clip_count":len(animations),"accessor_count":len(access_map),
      "mapped_animated_node_count":len(node_ids),"decoded_accessors_equal":True}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=pathlib.Path)
    ap.add_argument("--output", type=pathlib.Path, required=True)
    ap.add_argument("--name")
    ap.add_argument("--lod1-triangles", type=int, default=3500)
    ap.add_argument("--lod2-triangles", type=int, default=1250)
    ap.add_argument("--generate-missing-uv", action="store_true")
    ap.add_argument("--drop-lod1-shapes", action="store_true")
    ap.add_argument("--drop-lod2-shapes", action="store_true")
    ap.add_argument("--detail-pattern", default=r"face|hair|eye|brow|teeth|mouth|lash")
    ap.add_argument("--animation-mode", choices=("ACTIONS","NLA_TRACKS"), default="NLA_TRACKS")
    ap.add_argument("--geometry-only", action="store_true", help="Mesh-only animations: test or shared animation library integration")
    ap.add_argument("--billboard-metadata", type=pathlib.Path)
    ap.add_argument("--expected-billboard-source-sha256", help="Fail unless atlas source SHA matches designated art GLB")
    ap.add_argument("--min-clips", type=int, default=1)
    ap.add_argument("--reference-glb",type=pathlib.Path,help="Compare joint hierarchy/binds, morph names and clip timing against existing LOD0")
    ap.add_argument("--skip-lod0",action="store_true",help="Reduce only LOD1/2; requires existing --reference-glb")
    ap.add_argument("--copy-reference-animations",action=argparse.BooleanOptionalAction,default=None,help="Reuse exact reference GLB action buffers instead of repeated Blender baking (default with --skip-lod0)")
    ap.add_argument("--billboard-only", action="store_true", help="Attach validated rendered sprites to existing LOD manifest")
    args = ap.parse_args(argv)
    source = args.source.resolve(strict=True)
    if source.suffix.lower() not in (".blend", ".glb"):
        ap.error("source must be .blend or .glb")
    if args.copy_reference_animations is None:
        args.copy_reference_animations=bool(args.skip_lod0 and args.reference_glb and not (args.geometry_only or args.drop_lod1_shapes or args.drop_lod2_shapes))
    if args.skip_lod0 and not args.reference_glb:ap.error("--skip-lod0 requires --reference-glb")
    if args.copy_reference_animations and (not args.reference_glb or args.geometry_only or args.drop_lod1_shapes or args.drop_lod2_shapes):ap.error("--copy-reference-animations requires reference GLB and retained morphs/animations")
    if not (0 < args.lod2_triangles < args.lod1_triangles):
        ap.error("LOD2 must be positive and smaller than LOD1")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    name = args.name or source.stem
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
        ap.error("invalid output name")
    if args.billboard_only:
        if args.billboard_metadata is None:
            ap.error("--billboard-only needs --billboard-metadata")
        dest=output/"lod_manifest.json"
        result=json.loads(dest.read_text()) if dest.exists() else {"schema":1,"tiers":[]}
        result["billboard"]=billboard_metadata(args.billboard_metadata,output,name,args.expected_billboard_source_sha256)
        dest.write_text(json.dumps(result,indent=2)+"\n")
        print(f"BILLBOARD_VALIDATION_PASS {dest}")
        return
    result = {"schema":1,"source":source.name,"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
              "tiers":[], "source_note":"Source geometry unchanged; output LODs require visual review.",
              "blender_version":bpy.app.version_string, "rig_animations_embedded":not args.geometry_only}
    base_triangles = None
    base_clips = None
    base_durations = None
    base_morph_names = None
    baseline_rig = None
    if args.reference_glb is not None:
        ref=args.reference_glb.resolve(strict=True)
        base=validate(ref,Policy(min_clips=0 if args.geometry_only else args.min_clips))
        if not base.ok:raise RuntimeError("Reference GLB failed: "+str(base.issues))
        base_clips=set(base.metrics["clip_durations_s"]) if not args.geometry_only else set()
        base_durations=base.metrics["clip_durations_s"]
        base_morph_names=base.metrics["morph_targets"]
        baseline_rig=rig_signature(ref)
        result["baseline_existing_glb"]={"name":ref.name,"sha256":base.metrics["sha256"],
           "triangles":base.metrics["triangles"],"joint_counts":base.metrics["joint_counts"],"clips":len(base_clips),
           "morph_targets":base.metrics["morph_target_count"],"not_duplicated":args.skip_lod0}
    tiers=((1,args.lod1_triangles),(2,args.lod2_triangles)) if args.skip_lod0 else ((0,None),(1,args.lod1_triangles),(2,args.lod2_triangles))
    for tier, budget in tiers:
        meshes, rigs = load_source(source)
        uv_log = {m.name:ensure_uv(m,args.generate_missing_uv) for m in meshes}
        original = sum(mesh_triangles(m) for m in meshes)
        if base_triangles is None:
            base_triangles = original
        allocate = allocate_budget(meshes, min(original, budget), args.detail_pattern) if budget else {}
        decimate_log = {}
        if budget is not None and original > budget:
            for m in meshes:
                decimate_log[m.name] = decimate(m, allocate[m.name],
                                                 args.drop_lod1_shapes if tier == 1 else args.drop_lod2_shapes)
        weight_log = {m.name:normalize_weights(m) for m in meshes}
        output_glb = output / f"{name}_lod{tier}.glb"
        export(output_glb,meshes,rigs,include_animations=not args.geometry_only and not args.copy_reference_animations,animation_mode=args.animation_mode)
        animation_transfer=None
        if args.copy_reference_animations:
            compare_rigs(baseline_rig,rig_signature(output_glb))
            animation_transfer=copy_reference_animation_tracks(ref,output_glb)
        verdict = validate(output_glb, Policy(min_clips=0 if args.geometry_only else args.min_clips,
                                              max_triangles=budget or 0))
        if not verdict.ok:
            raise RuntimeError(f"LOD{tier} validation failed: {verdict.issues}")
        candidate_rig=rig_signature(output_glb)
        if baseline_rig is None:baseline_rig=candidate_rig
        rig_check=compare_rigs(baseline_rig,candidate_rig)
        clip_set = set(verdict.metrics["clip_durations_s"])
        if base_clips is None:
            base_clips = clip_set
            base_durations=verdict.metrics["clip_durations_s"]
        if clip_set != base_clips:
            raise RuntimeError(f"LOD{tier}: animation clip names do not match LOD0")
        if any(abs(verdict.metrics["clip_durations_s"][key]-base_durations[key])>.05 for key in base_clips):
            raise RuntimeError(f"LOD{tier}: clip timing changed during decimation")
        morph_names=verdict.metrics["morph_targets"]
        if base_morph_names is None:
            base_morph_names=morph_names
        deliberately_dropped=(args.drop_lod1_shapes if tier==1 else args.drop_lod2_shapes if tier==2 else False)
        if morph_names!=base_morph_names and not deliberately_dropped:
            raise RuntimeError(f"LOD{tier}: named morph target sets do not match LOD0")
        result["tiers"].append({"level":tier,"file":output_glb.name,"target_triangles":budget,
                                "actual_triangles":verdict.metrics["triangles"],
                                "file_bytes":verdict.metrics["file_bytes"],"uvs":uv_log,
                                "weights":weight_log,"decimation":decimate_log,"rig_comparison":rig_check,"animation_transfer":animation_transfer,"validation":{**verdict.__dict__,"path":output_glb.name}})
    result["billboard"] = billboard_metadata(args.billboard_metadata,output,name,args.expected_billboard_source_sha256)
    result["source_triangles"] = base_triangles
    result["visual_status"] = "NOT_REVIEWED"
    dest = output / "lod_manifest.json"
    dest.write_text(json.dumps(result,indent=2)+"\n")
    print(f"LOD_PIPELINE_PASS {dest}")


if __name__ == "__main__":
    try:
        main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
    except Exception as exc:
        print(f"LOD_PIPELINE_FAILED: {exc}", file=sys.stderr)
        raise
