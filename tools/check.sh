#!/usr/bin/env bash
# All headless checks of the rig library, side by side. GODOT names the engine (4.5.1).
set -u
cd "$(dirname "$0")/../rig-preview"
G="${GODOT:-godot}"
OUT="$(mktemp -d)"
"$G" --headless --path . --import > "$OUT/import.log" 2>&1
grep -E "SCRIPT ERROR|^ERROR" "$OUT/import.log" && { echo "import failed"; exit 1; }
i=0
for g in "clips" "legs terrain joints" "tools motion node" "wardrobe" "beasts" "modular demo"; do
  i=$((i+1))
  timeout 170 "$G" --headless --path . -s tests/run.gd -- $g > "$OUT/$i.log" 2>&1 &
done
wait
timeout 60 "$G" --headless --path . -s tests/run.gd -- speed > "$OUT/7.log" 2>&1     # alone, or the others slow it down
bad=0
for n in 1 2 3 4 5 6 7; do
  grep -vE "^Godot|^$" "$OUT/$n.log" | cut -c1-220 | head -${LINES_MAX:-40}
  grep -q "^PASSED" "$OUT/$n.log" || bad=1
  grep -qE "SCRIPT ERROR|^ERROR" "$OUT/$n.log" && bad=1
done
[ $bad = 0 ] && echo "ALL PASSED" || echo "SOMETHING FAILED"
exit $bad
