#!/usr/bin/env bash
# Copies the runtime and its data into a game: tools/rigs/to_game.sh PATH/godot
# The demo's Modular Char adapter stays here. Both sides note which library version it is.
set -euo pipefail
from="$(cd "$(dirname "$0")/../../rig-preview/addons/sprite_rigs" && pwd)"
to="$1/addons/sprite_rigs"
mkdir -p "$to/data"
cp "$from"/{figure,fx,library,node,two_bone_ik}.gd "$from"/{figure,fx,library,node,two_bone_ik}.gd.uid "$to/"
cp "$from"/data/*.{json,png,import} "$to/data/"
git -C "$from" rev-parse HEAD > "$to/SOURCE_COMMIT"
