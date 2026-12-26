#!/usr/bin/env bash
# Rebuild everything from code. Needs: pip install bpy numpy pillow ; GODOT=<godot 4.5 binary>
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 3D/tools/build.py > /dev/null
S=3D/tools/sprites.py
rm -rf 2D/sprite_atlases 2D/metadata
python3 $S --lod3 > /dev/null
python3 $S --character base_peasant --clips idle walk_fwd --sizes 512 256 128 > /dev/null
python3 $S --character blacksmith --clips forge_hammer --directions 4 --frames 16 > /dev/null
python3 $S --character base_knight --clips run_fwd --view iso > /dev/null
python3 $S --character farmer --clips till_hoe --directions 4 --frames 24 --view side --sizes 256 > /dev/null
for p in compare professions turn gif; do python3 3D/tools/render.py $p > /dev/null; done
if [ -n "${GODOT:-}" ]; then
  "$GODOT" --headless --path 3D --import > /dev/null 2>&1
  "$GODOT" --headless --path 3D --script res://tests/godot_test.gd
fi
