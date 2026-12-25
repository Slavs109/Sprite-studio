#!/usr/bin/env bash
# Imports a copy of the pack into an empty Godot project, at two depths, and loads every resource. G is the engine.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
for place in pack art/shared/medieval-paper-craft; do
  mkdir -p "$work/$place"
  cp -r "$here/../../assets/medieval-paper-craft/." "$work/$place/"
  rm -rf "$work/$place/source" "$work/$place/review" "$work/$place/expansion"
  printf 'config_version=5\n[application]\nconfig/name="Pack check"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n' > "$work/project.godot"
  cp "$here/godot_check.gd" "$work/check.gd"
  "$G" --headless --path "$work" --import > "$work/import.log" 2>&1
  if grep -E 'ERROR|Failed' "$work/import.log"; then exit 1; fi
  if [[ -n "${CAPTURE:-}" ]]; then
    PACK="res://$place" xvfb-run -a -s '-screen 0 1920x1500x24' "$G" --path "$work" --resolution 1920x1500 --audio-driver Dummy -s check.gd 2>&1 | tee "$work/run.log"
  else
    PACK="res://$place" "$G" --headless --path "$work" -s check.gd 2>&1 | tee "$work/run.log"
  fi
  if grep -E 'ERROR|FAILED|WARNING: .*res' "$work/run.log"; then exit 1; fi
  rm -rf "${work:?}/$place"
done
