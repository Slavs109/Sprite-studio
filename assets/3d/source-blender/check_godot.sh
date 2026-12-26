#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/models" "$tmp/cache" "$tmp/config" "$tmp/data"
export XDG_CACHE_HOME="$tmp/cache" XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data"
cp "$here"/../exports-glb/*.glb "$tmp/models/"
cp "$here"/verify_godot.gd "$tmp/"
printf '[application]\nconfig/name="Citizen asset QA"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n' > "$tmp/project.godot"
"${GODOT:-godot}" --headless --editor --path "$tmp" --import
"${GODOT:-godot}" --headless --path "$tmp" --script verify_godot.gd
