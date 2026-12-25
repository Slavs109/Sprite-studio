#!/usr/bin/env bash
# On the emulator: install, let the demo measure itself and show everyone, keep the numbers and pictures.
set -euo pipefail
out=evidence; mkdir -p "$out"
pkg=com.slavs109.spritestudio.rigs
adb shell settings put global hide_error_dialogs 1
adb shell settings put secure immersive_mode_confirmations confirmed
adb install -r build/rig-preview.apk
adb logcat -c
adb shell monkey -p "$pkg" -c android.intent.category.LAUNCHER 1 >/dev/null
shots=0
for i in $(seq 1 100); do
  sleep 3
  adb logcat -d -s godot:V AndroidRuntime:E > "$out/log.txt" || true
  if grep -qE "FATAL EXCEPTION|SCRIPT ERROR" "$out/log.txt"; then echo "crashed"; cat "$out/log.txt"; exit 1; fi
  if [[ $((i % 4)) == 0 && $shots -lt 24 ]]; then shots=$((shots+1)); adb exec-out screencap -p > "$out/$(printf %02d $shots).png"; fi
  if grep -q "RIG_BENCH done" "$out/log.txt"; then break; fi
done
sleep 2; adb exec-out screencap -p > "$out/last.png"
adb shell dumpsys meminfo "$pkg" | head -45 > "$out/meminfo.txt" || true
grep -oE "RIG_(BENCH|SHOW) .*" "$out/log.txt" | tee "$out/bench.txt"
grep -q "RIG_BENCH done" "$out/bench.txt"
[[ "$(grep -c RIG_SHOW "$out/bench.txt")" == 25 ]]
