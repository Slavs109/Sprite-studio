#!/bin/sh
# usage: GODOT=/path/to/godot sh source/godot_test.sh [work_dir]    imports every GLB and runs godot/test_witch.gd
H=$(cd "$(dirname "$0")/.." && pwd); T=${1:-/tmp/premium-witch-godot}; GD=${GODOT:-godot}; rm -rf "$T"; mkdir -p "$T"
cp -r "$H"/*.glb "$H"/witch.json "$H"/modules "$H"/textures "$H"/godot/* "$T"/
"$GD" --headless --path "$T" --import > "$T/import.log" 2>&1; grep -E '^(ERROR|SCRIPT ERROR)' "$T/import.log"
"$GD" --headless --path "$T" -s test_witch.gd
