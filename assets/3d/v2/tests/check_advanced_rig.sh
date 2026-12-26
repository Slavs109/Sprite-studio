#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data" XDG_CACHE_HOME="$tmp/cache"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME"
"${BLENDER:-blender}" -b -t 2 --factory-startup --python-exit-code 1 --python "$here/test_advanced_rig_blender.py" -- "$tmp"
cat >"$tmp/project.godot" <<'GD'
config_version=5
[application]
config/name="Rig technical validation"
[rendering]
renderer/rendering_method="gl_compatibility"
GD
cp "$here/verify_advanced_rig_godot.gd" "$tmp/verify.gd"
"${GODOT:-godot}" --headless --editor --path "$tmp" --import
"${GODOT:-godot}" --headless --path "$tmp" -s verify.gd --quit-after 300
