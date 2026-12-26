#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)";trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{cache,config,data,home}
export XDG_CACHE_HOME="$tmp/cache" XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data" HOME="$tmp/home"
cp "$here/verify_role_lod_catalogue.gd" "$tmp/"
printf '[application]\nconfig/name="Citizen Catalogue LOD QA"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n' > "$tmp/project.godot"
"${GODOT:-godot}" --headless --path "$tmp" --script verify_role_lod_catalogue.gd -- "$(realpath "$1")"
