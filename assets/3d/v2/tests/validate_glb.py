#!/usr/bin/env python3
"""Dependency-free structural and skin/UV/material QA for self-contained game GLBs.

Validating data does not establish reference fidelity, mesh deformation quality,
texture rights, visual clipping, Android performance, or animation realism.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import pathlib
import struct
from collections import Counter
from dataclasses import dataclass, field

COMPONENTS = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2),
              5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4,
         "MAT2": 4, "MAT3": 9, "MAT4": 16}


class InvalidGLB(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise InvalidGLB(message)


class GLB:
    def __init__(self, path):
        self.path = pathlib.Path(path)
        data = self.path.read_bytes()
        need(len(data) >= 20, "Incomplete GLB header")
        magic, version, length = struct.unpack_from("<4sII", data)
        need(magic == b"glTF" and version == 2 and length == len(data), "GLB header mismatch")
        offset = 12
        chunks = {}
        while offset < length:
            need(offset + 8 <= length, "Truncated chunk header")
            size, tag = struct.unpack_from("<I4s", data, offset)
            offset += 8
            need(size % 4 == 0 and offset + size <= length, "Unaligned or truncated chunk")
            need(tag not in chunks, f"Duplicate chunk: {tag!r}")
            chunks[tag] = data[offset:offset + size]
            offset += size
        need(b"JSON" in chunks and next(iter(chunks)) == b"JSON", "Missing first JSON chunk")
        self.doc = json.loads(chunks[b"JSON"].decode("utf-8"))
        self.binary = chunks.get(b"BIN\x00", b"")
        self.sha256 = hashlib.sha256(data).hexdigest()
        self.length = length
        buffers = self.doc.get("buffers", [])
        need(len(buffers) == 1 and "uri" not in buffers[0], "Expected one GLB-embedded binary buffer")
        need(0 <= len(self.binary) - buffers[0]["byteLength"] <= 3, "GLB BIN length mismatch")
        self.cache = {}
        for i, view in enumerate(self.doc.get("bufferViews", [])):
            start = view.get("byteOffset", 0)
            need(view.get("buffer") == 0 and start >= 0 and view["byteLength"] >= 0 and
                 start + view["byteLength"] <= buffers[0]["byteLength"], f"Buffer view {i} out of bounds")

    def array(self, index):
        if index in self.cache:
            return self.cache[index]
        accessors = self.doc.get("accessors", [])
        need(isinstance(index, int) and 0 <= index < len(accessors), f"Invalid accessor index: {index}")
        a = accessors[index]
        ctype = a["componentType"]
        kind = a["type"]
        count = a["count"]
        need(ctype in COMPONENTS and kind in WIDTH and count >= 0, f"Accessor {index} has invalid format/count")
        fmt, size = COMPONENTS[ctype]
        width = WIDTH[kind]
        # glTF requires column alignment on matrices with byte/short components.
        # This validator supports FLOAT matrices (inverse bind transforms) and
        # scalar/vector formats; no silent mis-parsing of other matrix encodings.
        need(not kind.startswith("MAT") or ctype == 5126,
             f"Accessor {index}: non-float matrix format not supported by validator")
        count_bytes = width * size
        fmtstr = "<" + fmt * width

        def unpack(view_number, relative, n, item_fmt, item_bytes, allow_stride):
            views = self.doc.get("bufferViews", [])
            need(isinstance(view_number, int) and 0 <= view_number < len(views),
                 f"Accessor {index}: invalid buffer view")
            v = views[view_number]
            start = v.get("byteOffset", 0) + relative
            stride = v.get("byteStride", item_bytes) if allow_stride else item_bytes
            need(stride >= item_bytes and relative >= 0, f"Accessor {index}: invalid stride/offset")
            need(relative + ((n - 1) * stride + item_bytes if n else 0) <= v["byteLength"],
                 f"Accessor {index}: read exceeds buffer view")
            return [struct.unpack_from(item_fmt, self.binary, start + t * stride) for t in range(n)]

        if "bufferView" in a:
            rows = unpack(a["bufferView"], a.get("byteOffset", 0), count, fmtstr, count_bytes, True)
        else:
            rows = [(0,) * width] * count
        if "sparse" in a:
            sp = a["sparse"]
            ni = sp["count"]
            si = sp["indices"]
            sv = sp["values"]
            need(0 < ni <= count and si["componentType"] in (5121, 5123, 5125), "Invalid sparse accessor")
            ifmt, ibytes = COMPONENTS[si["componentType"]]
            sparse_ids = unpack(si["bufferView"], si.get("byteOffset", 0), ni,
                                "<" + ifmt, ibytes, False)
            sparse_values = unpack(sv["bufferView"], sv.get("byteOffset", 0), ni,
                                   fmtstr, count_bytes, False)
            last = -1
            for (ix,), val in zip(sparse_ids, sparse_values):
                need(last < ix < count, "Sparse indices must be unique, sorted and in range")
                rows[ix] = val
                last = ix
        if a.get("normalized"):
            need(ctype in (5120, 5121, 5122, 5123), "Invalid normalized accessor type")
            divisors = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}
            d = divisors[ctype]
            rows = [tuple(max(-1., float(x) / d) for x in row) for row in rows]
        need(all(math.isfinite(x) for row in rows for x in row), f"Accessor {index}: NaN or infinity")
        self.cache[index] = rows
        return rows


@dataclass
class Policy:
    min_joints: int = 0
    max_joints: int = 100
    min_clips: int = 0
    require_uv: bool = True
    require_skin: bool = True
    max_triangles: int = 0
    weight_tolerance: float = 0.025


@dataclass
class Verdict:
    path: str
    ok: bool = False
    issues: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    metrics: dict = field(default_factory=dict)

    def error(self, msg):
        self.issues.append(msg)


def validate(path, policy=None):
    policy = policy or Policy()
    verdict = Verdict(str(path))
    try:
        g = GLB(path)
        d = g.doc
        verdict.metrics.update({"sha256": g.sha256, "file_bytes": g.length})
        nodes, meshes, skins = (d.get(k, []) for k in ("nodes", "meshes", "skins"))
        materials, images, textures = (d.get(k, []) for k in ("materials", "images", "textures"))
        need(d.get("asset", {}).get("version") == "2.0", "Expected glTF 2.0")
        need(bool(meshes) and bool(nodes), "No meshes/nodes")
        if policy.require_skin:
            need(bool(skins), "No skins")
        children_to_parent = {}
        for i, n in enumerate(nodes):
            for child in n.get("children", []):
                need(isinstance(child, int) and 0 <= child < len(nodes) and child != i, "Invalid node child")
                need(child not in children_to_parent, "Node has multiple parents")
                children_to_parent[child] = i
        for i in range(len(nodes)):
            seen = set()
            k = i
            while k in children_to_parent:
                need(k not in seen, "Node hierarchy cycle")
                seen.add(k)
                k = children_to_parent[k]
        joint_counts = []
        joint_names = set()
        for i, skin in enumerate(skins):
            joints = skin["joints"]
            need(len(set(joints)) == len(joints), f"Skin {i}: duplicate joints")
            need(all(isinstance(j, int) and 0 <= j < len(nodes) for j in joints), f"Skin {i}: invalid joints")
            joint_counts.append(len(joints))
            joint_names.update(nodes[j].get("name", str(j)) for j in joints)
            need(policy.min_joints <= len(joints) <= policy.max_joints, f"Skin {i}: {len(joints)} joints outside policy")
            if "inverseBindMatrices" in skin:
                mats = g.array(skin["inverseBindMatrices"])
                need(len(mats) == len(joints) and all(len(m) == 16 for m in mats), f"Skin {i}: invalid inverse binds")
        for i, image in enumerate(images):
            need("bufferView" in image or str(image.get("uri", "")).startswith("data:"),
                 f"Image {i}: external texture dependency")
            if "bufferView" in image:
                need(0 <= image["bufferView"] < len(d["bufferViews"]) and
                     image.get("mimeType") in ("image/png", "image/jpeg", "image/webp", "image/ktx2", "image/avif"),
                     f"Image {i}: invalid embedded image")
        for i, tex in enumerate(textures):
            src = tex.get("source")
            if src is None:
                for ext in ("KHR_texture_basisu", "EXT_texture_webp", "EXT_texture_avif"):
                    src = tex.get("extensions", {}).get(ext, {}).get("source")
                    if src is not None:
                        break
            need(src is not None and 0 <= src < len(images), f"Texture {i}: invalid source")
        for i, mat in enumerate(materials):
            pbr = mat.get("pbrMetallicRoughness", {})
            for k in ("roughnessFactor", "metallicFactor"):
                need(0 <= pbr.get(k, 1) <= 1, f"Material {i}: invalid {k}")
            rgba = pbr.get("baseColorFactor", [1.] * 4)
            need(len(rgba) == 4 and all(0 <= x <= 1 for x in rgba), f"Material {i}: invalid baseColorFactor")
            for container in (mat, pbr):
                for k, value in container.items():
                    if k.endswith("Texture") and isinstance(value, dict):
                        need("index" in value and 0 <= value["index"] < len(textures),
                             f"Material {i}: invalid {k} reference")
        tri_count = vertices = primitives = weighted = missing_uv = bad_uv = 0
        morph_targets = {}
        morph_default_weights = {}
        # Validate mesh instances against the actual skin used by each node.
        for ni, node in enumerate(nodes):
            if "mesh" not in node:
                continue
            mi = node["mesh"]
            need(0 <= mi < len(meshes), f"Node {ni}: invalid mesh")
            si = node.get("skin")
            need(si is None or 0 <= si < len(skins), f"Node {ni}: invalid skin")
            if policy.require_skin:
                need(si is not None, f"Node {ni}: mesh {mi} unskinned")
            for pi, prim in enumerate(meshes[mi]["primitives"]):
                label = f"Mesh {mi} primitive {pi}"
                a = prim.get("attributes", {})
                need("POSITION" in a, f"{label}: missing POSITION")
                pos = g.array(a["POSITION"])
                need(len(pos) >= 3 and all(len(v) == 3 for v in pos), f"{label}: invalid positions")
                vertices += len(pos)
                primitives += 1
                need("NORMAL" in a, f"{label}: missing NORMAL")
                normals = g.array(a["NORMAL"])
                need(len(normals) == len(pos) and all(len(v) == 3 and
                     0.90 <= math.sqrt(sum(x*x for x in v)) <= 1.1 for v in normals), f"{label}: invalid normals")
                ids = g.array(prim["indices"]) if "indices" in prim else [(i,) for i in range(len(pos))]
                need(prim.get("mode", 4) == 4 and len(ids) % 3 == 0, f"{label}: not triangle list")
                need(all(len(x) == 1 and isinstance(x[0], int) and 0 <= x[0] < len(pos) for x in ids),
                     f"{label}: out-of-range triangle index")
                tri_count += len(ids) // 3
                if "TEXCOORD_0" not in a:
                    missing_uv += 1
                    if policy.require_uv:
                        verdict.error(f"{label}: no TEXCOORD_0")
                else:
                    uv = g.array(a["TEXCOORD_0"])
                    if len(uv) != len(pos) or any(len(x) != 2 for x in uv) or len(set(uv)) < 3:
                        bad_uv += 1
                        verdict.error(f"{label}: malformed or collapsed UV coordinates")
                need("material" in prim and 0 <= prim["material"] < len(materials), f"{label}: missing/invalid material")
                targets=prim.get("targets",[])
                mesh=meshes[mi]
                names=mesh.get("extras",{}).get("targetNames",[])
                if targets:
                    need(len(names)==len(targets) and len(set(names))==len(names),f"{label}: invalid named morph targets")
                    if "weights" in mesh:
                        need(len(mesh["weights"])==len(targets), f"{label}: invalid default morph weights")
                    morph_targets[mesh.get("name",str(mi))]=names
                    weights=mesh.get("weights",[0.]*len(targets))
                    need(all(math.isfinite(w) for w in weights),f"{label}: invalid default morph weight")
                    morph_default_weights[mesh.get("name",str(mi))]=weights
                    for t in targets:
                        need("POSITION" in t,f"{label}: morph target missing POSITION displacement")
                        for attr,access in t.items():
                            need(attr in ("POSITION","NORMAL","TANGENT"),f"{label}: unsupported morph attribute")
                            delta=g.array(access)
                            need(len(delta)==len(pos) and all(len(x)==3 for x in delta),f"{label}: invalid morph displacement accessor")
                if si is not None:
                    sets = sorted(int(k.rsplit("_", 1)[1]) for k in a if k.startswith("JOINTS_"))
                    need(sets and sets == list(range(len(sets))), f"{label}: JOINTS sets do not start at 0")
                    need(all("WEIGHTS_" + str(j) in a for j in sets), f"{label}: missing WEIGHTS set")
                    all_weights = [g.array(a["WEIGHTS_" + str(j)]) for j in sets]
                    all_joints = [g.array(a["JOINTS_" + str(j)]) for j in sets]
                    need(all(len(arr) == len(pos) and all(len(row) == 4 for row in arr)
                             for arr in all_weights + all_joints), f"{label}: invalid skin attribute dimensions")
                    num_joints = len(skins[si]["joints"])
                    for v in range(len(pos)):
                        total = sum(sum(w[v]) for w in all_weights)
                        need(abs(total - 1.0) <= policy.weight_tolerance,
                             f"{label}: vertex {v} weights sum to {total:.5f}")
                        need(all(0 <= j < num_joints and isinstance(j, int)
                                 for js in all_joints for j in js[v]), f"{label}: vertex {v} joint out of range")
                        need(all(0 <= w <= 1.0 for ws in all_weights for w in ws[v]),
                             f"{label}: vertex {v} invalid weight")
                        weighted += 1
        if not policy.require_uv and missing_uv:
            verdict.warnings.append(f"{missing_uv} primitives have no UV0; legacy-only policy, not a v2 fidelity pass")
        animations = d.get("animations", [])
        names = [a.get("name", "") for a in animations]
        need(len(animations) >= policy.min_clips, "Insufficient animation clips")
        need(len(set(names)) == len(names) and all(names), "Unnamed/duplicate animation clips")
        durations = {}
        for ai, anim in enumerate(animations):
            label = f"Animation {names[ai]}"
            samplers = anim["samplers"]
            length = 0.
            need(anim["channels"], f"{label}: missing animation channels")
            for c in anim["channels"]:
                target = c.get("target", {})
                need("node" in target and 0 <= target["node"] < len(nodes) and
                     target.get("path") in ("translation", "rotation", "scale", "weights"), f"{label}: invalid target")
                need(0 <= c["sampler"] < len(samplers), f"{label}: invalid sampler")
                s = samplers[c["sampler"]]
                ts = g.array(s["input"])
                seek = g.array(s["output"])
                need(bool(ts) and all(len(x) == 1 for x in ts) and ts[0][0] >= 0 and
                     all(x[0] < y[0] for x, y in zip(ts, ts[1:])), f"{label}: invalid key times")
                interp = s.get("interpolation", "LINEAR")
                need(interp in ("LINEAR", "STEP", "CUBICSPLINE"), f"{label}: invalid interpolation")
                multiplier = 3 if interp == "CUBICSPLINE" else 1
                if target["path"] == "weights":
                    need(len(seek) >= len(ts)*multiplier and len(seek) % (len(ts)*multiplier) == 0,
                         f"{label}: mismatched morph keys")
                else:
                    expected_width = 4 if target["path"] == "rotation" else 3
                    need(len(seek) == len(ts)*multiplier and all(len(x) == expected_width for x in seek),
                         f"{label}: mismatched transform keys")
                length = max(length, ts[-1][0])
            need(length > 0., f"{label}: zero-duration clip")
            durations[names[ai]] = round(length, 5)
        if policy.max_triangles:
            need(tri_count <= policy.max_triangles, f"{tri_count} triangles exceed budget {policy.max_triangles}")
        verdict.metrics.update({"triangles": tri_count, "vertices": vertices, "mesh_instances": sum("mesh" in n for n in nodes),
                                "primitives": primitives, "joint_counts": joint_counts,
                                "joint_names": sorted(joint_names), "normalized_skinned_vertices": weighted,
                                "materials": len(materials), "embedded_images": len(images),
                                "missing_uv_primitive_count": missing_uv, "bad_uv_primitive_count": bad_uv,
                                "clip_count": len(animations), "clip_durations_s": durations,
                                "morph_targets":morph_targets,"morph_default_weights":morph_default_weights,"morph_target_count":sum(len(v) for v in morph_targets.values())})
    except (InvalidGLB, KeyError, IndexError, TypeError, ValueError, OSError, struct.error) as exc:
        verdict.error(str(exc))
    verdict.ok = not verdict.issues
    return verdict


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



def verify_provenance(asset_paths, manifest, repo_root):
    """Check coverage and documented source/author/license; not legal clearance."""
    with pathlib.Path(manifest).open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    failures = []
    accepted = []
    for file in asset_paths:
        path = pathlib.Path(file).resolve().relative_to(pathlib.Path(repo_root).resolve()).as_posix()
        matches = [r for r in rows if path == r["asset_path"].rstrip("/") or
                   path.startswith(r["asset_path"].rstrip("/") + "/")]
        if not matches:
            failures.append({"asset": path, "reason": "No provenance record"})
            continue
        best = max(matches, key=lambda r: len(r["asset_path"]))
        if not all(best.get(k, "").strip() for k in ("author", "license", "source_url")):
            failures.append({"asset": path, "reason": "Incomplete provenance record"})
        elif not best.get("license_url", "").strip() and not best["license"].lower().startswith("project-owned"):
            failures.append({"asset": path, "reason": "License URL/documentation missing"})
        else:
            accepted.append({"asset": path, "scope": best["asset_path"], "license": best["license"],
                             "source": best["source_url"]})
    return {"ok": not failures, "documented_coverage": accepted, "failures": failures,
            "scope": "Manifest coverage only; independently review upstream rights and attribution."}


def cli(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("models", nargs="+", type=pathlib.Path)
    ap.add_argument("--legacy-no-uv", action="store_true", help="Explicit legacy diagnostic only")
    ap.add_argument("--allow-unskinned", action="store_true", help="Validate standalone accessories/LOD3")
    ap.add_argument("--min-joints", type=int, default=0)
    ap.add_argument("--max-joints", type=int, default=100)
    ap.add_argument("--min-clips", type=int, default=0)
    ap.add_argument("--max-triangles", type=int, default=0)
    ap.add_argument("--provenance-manifest", type=pathlib.Path)
    ap.add_argument("--repo-root", type=pathlib.Path)
    ap.add_argument("--report", type=pathlib.Path)
    args = ap.parse_args(argv)
    policy = Policy(args.min_joints, args.max_joints, args.min_clips, not args.legacy_no_uv,
                    not args.allow_unskinned, args.max_triangles)
    results = [validate(m, policy).__dict__ for m in args.models]
    provenance = None
    if args.provenance_manifest:
        if not args.repo_root:
            ap.error("--provenance-manifest requires --repo-root")
        provenance = verify_provenance(args.models, args.provenance_manifest, args.repo_root)
    report = {"schema": 1, "ok": all(r["ok"] for r in results) and (provenance is None or provenance["ok"]),
              "policy": policy.__dict__, "assets": results, "provenance": provenance}
    output = json.dumps(report, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output + "\n")
    print(output)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(cli())
