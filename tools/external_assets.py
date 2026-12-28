#!/usr/bin/env python3
"""List, fetch and verify pinned external model packs. No game export or code execution."""
import argparse
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "assets/3d/external/catalog.json"

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def gltf_document(path, data):
    if path.suffix.lower() == ".gltf":
        return json.loads(data)
    if len(data) < 20:
        raise ValueError("short GLB")
    magic, version, length, chunk, chunk_type = struct.unpack_from("<4sIIII", data)
    if magic != b"glTF" or version != 2 or length != len(data) or chunk_type != 0x4E4F534A or 20 + chunk > len(data):
        raise ValueError("invalid GLB v2 header")
    return json.loads(data[20:20+chunk])

def verify_pack(pack):
    base = ROOT / pack["checkout_path"]
    if pack["delivery"] == "pinned_git_submodule":
        if not (base / ".git").exists():
            raise ValueError("not initialized; run --fetch " + pack["id"])
        sha = subprocess.check_output(["git", "-C", str(base), "rev-parse", "HEAD"], text=True).strip()
        if sha != pack["commit"]:
            raise ValueError("source commit mismatch")
        license_file = base / pack["license_path"]
        if "CC0" not in license_file.read_text(encoding="utf-8"):
            raise ValueError("missing CC0 license evidence")
    else:
        if not (ROOT / pack["license_path"]).is_file():
            raise ValueError("missing license receipt")
    for m in pack["models"]:
        f = base / m["path"]
        data = f.read_bytes()
        if git_blob(data) != m["git_blob_sha1"] or ("bytes" in m and len(data) != m["bytes"]):
            raise ValueError("blob mismatch: " + str(f))
        g = gltf_document(f, data)
        for ref in g.get("buffers", []) + g.get("images", []):
            uri = ref.get("uri")
            if not uri or uri.startswith("data:"):
                continue
            u = urlsplit(uri)
            if u.scheme or u.netloc:
                raise ValueError("external URI: " + uri)
            dependency = (f.parent / unquote(u.path)).resolve()
            if not dependency.is_relative_to(base.resolve()) or not dependency.is_file():
                raise ValueError("missing or out-of-pack dependency: " + str(dependency))
    print(f"PASS {pack['id']}: {len(pack['models'])} model files; exact blob hashes and glTF dependencies")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true")
    mode.add_argument("--fetch", action="store_true")
    mode.add_argument("--verify", action="store_true")
    p.add_argument("packs", nargs="*", help="Pack IDs; omit to select all")
    args = p.parse_args()
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    selected = [x for x in catalog["packs"] if not args.packs or x["id"] in args.packs]
    missing = set(args.packs) - {x["id"] for x in selected}
    if missing:
        p.error("unknown pack ID(s): " + ", ".join(sorted(missing)))
    if args.list:
        for x in selected:
            print(f"{x['id']}: {x['model_file_count']} models | {x['license']} | {x['delivery']}")
        return
    errors = []
    for x in selected:
        try:
            if args.fetch and x["delivery"] == "pinned_git_submodule":
                subprocess.run(["git", "-C", str(ROOT), "submodule", "update", "--init", "--", x["checkout_path"]], check=True)
            verify_pack(x)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            errors.append(x["id"])
            print(f"FAIL {x['id']}: {exc}", file=sys.stderr)
    if errors:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
