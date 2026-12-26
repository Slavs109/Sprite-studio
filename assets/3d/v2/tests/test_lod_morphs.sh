#!/usr/bin/env bash
set -euo pipefail
[[ $# == 3 ]] || { echo "Usage: $0 LOD0.glb LOD1.glb LOD2.glb"; exit 2; }
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{cache,config,data,home,models}
export XDG_CACHE_HOME="$tmp/cache" XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data" HOME="$tmp/home"
for n in 0 1 2; do cp "$1" "$tmp/models/lod$n.glb"; shift; done
cp "$here/test_lod_morphs.gd" "$tmp/"
printf '[application]\nconfig/name="Citizen LOD Morph QA"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n' > "$tmp/project.godot"
"${GODOT:-godot}" --headless --editor --path "$tmp" --import
"${GODOT:-godot}" --headless --path "$tmp" --script test_lod_morphs.gd
