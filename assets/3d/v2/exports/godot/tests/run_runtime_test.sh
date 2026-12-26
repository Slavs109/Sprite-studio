#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
default_models="$(cd "$here/../../.." && pwd)/exports-glb"
model="${1:-$default_models/peasant.glb}"
donor="${2:-$default_models/farmer.glb}"
minimum="${3:-38}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data" XDG_CACHE_HOME="$tmp/cache"
mkdir -p "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME"
godot --headless --editor --path "$here" --import --quit
godot --headless --path "$here" --script tests/runtime_test.gd -- "$model" "$donor" "$minimum"
