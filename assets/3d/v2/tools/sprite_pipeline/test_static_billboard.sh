#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{cache,config,data,home}
export XDG_CACHE_HOME="$tmp/cache" XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data" HOME="$tmp/home"
cp "$here/test_static_billboard.gd" "$here/../../exports/godot/addons/tiny_citizen/citizen_billboard.gd" "$tmp/"
printf '[application]\nconfig/name="Citizen Static Billboard QA"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n' > "$tmp/project.godot"
if [[ $# -lt 1 ]]; then echo "Provide static metadata paths" >&2; exit 2; fi
declare -a absolute
for path in "$@"; do absolute+=("$(realpath "$path")"); done
"${GODOT:-godot}" --headless --path "$tmp" --script test_static_billboard.gd -- "${absolute[@]}"
