#!/usr/bin/env bash
set -euo pipefail
pkg=com.slavs109.frontierlookdev
mkdir -p results
adb shell svc wifi disable
adb shell svc data disable
adb shell am force-stop "$pkg"
adb shell am start -W -n "$pkg/.MainActivity"
for _ in $(seq 1 25); do
 timeout 20 adb shell uiautomator dump /sdcard/frontier.xml >/dev/null || true
 adb shell cat /sdcard/frontier.xml > results/frontier-offline.xml || true
 if grep -q 'Ready: farmer' results/frontier-offline.xml; then break; fi
 sleep 2
done
grep -q 'Ready: farmer' results/frontier-offline.xml
adb exec-out screencap -p > results/frontier-offline.png
adb shell dumpsys meminfo "$pkg" > results/frontier-offline-memory.txt
adb shell dumpsys gfxinfo "$pkg" > results/frontier-offline-rendering.txt
adb logcat -d > results/frontier-offline-logcat.txt
adb shell svc wifi enable
adb shell svc data enable
echo 'Offline real farmer 3D launch verified'
