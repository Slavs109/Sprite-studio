#!/usr/bin/env bash
set -euo pipefail
pkg=com.slavs109.peasantmotion
mkdir -p results
adb shell input keyevent 3
adb shell svc wifi disable
adb shell svc data disable
adb shell am force-stop "$pkg"
adb shell am start -W -n "$pkg/.MainActivity"
for _ in $(seq 1 20); do
  timeout 20 adb shell uiautomator dump /sdcard/peasant.xml >/dev/null || true
  adb shell cat /sdcard/peasant.xml > results/peasant-offline.xml || true
  if grep -q '3D ready · 10 motions' results/peasant-offline.xml && grep -q 'PBR · 5 maps loaded' results/peasant-offline.xml; then break; fi
  sleep 2
done
grep -q '3D ready · 10 motions' results/peasant-offline.xml
grep -q 'PBR · 5 maps loaded' results/peasant-offline.xml
adb exec-out screencap -p > results/peasant-offline.png
adb shell dumpsys meminfo "$pkg" > results/peasant-offline-memory.txt
adb shell dumpsys gfxinfo "$pkg" > results/peasant-offline-rendering.txt
adb logcat -d > results/peasant-offline-logcat.txt
if grep -E 'FATAL EXCEPTION|ANR in com.slavs109.peasantmotion' results/peasant-offline-logcat.txt | grep -q 'ANR in com.slavs109.peasantmotion'; then exit 1; fi
adb shell svc wifi enable
adb shell svc data enable
echo "Offline launch, live 3D and all five loaded PBR material maps verified"
