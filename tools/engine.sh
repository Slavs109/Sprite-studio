#!/usr/bin/env bash
# Pinned engine; with ANDROID_HOME and JAVA_HOME set, the Android templates too. From tiny-kingdom/tools/engine.sh.
set -euo pipefail
base=https://github.com/godotengine/godot-builds/releases/download/4.5.1-stable
tools_dir="${RUNNER_TEMP:-$HOME}/godot-engine"
mkdir -p "$tools_dir"
cd "$tools_dir"
fetch() {
  if [[ ! -s $1 ]]; then curl -fLsS --retry 2 "$base/$1" -o "$1"; fi
  printf '%s  %s\n' "$2" "$1" | sha512sum -c -
}
fetch Godot_v4.5.1-stable_linux.x86_64.zip 5bccbed65a94b82c7c319fdb15719ee8113a6e503976cc54e16f1c61fe95f3d74e5e40b8449b5bb89ff7f424574c20af01a4f5ef08b389e4dc338b245185b0b9
unzip -oq Godot_v4.5.1-stable_linux.x86_64.zip
ln -sf Godot_v4.5.1-stable_linux.x86_64 godot
if [[ "${1:-}" == --android ]]; then
fetch Godot_v4.5.1-stable_export_templates.tpz 8a65c73541184fbcf1a7afedb37c9c15ed0f3babdaafe36ff47ccc515548ac84bc7563ba5b94c253e6085b121ac608b7e03d35dfc0b2c8c690a646a8755b57e5
templates="$HOME/.local/share/godot/export_templates/4.5.1.stable"
mkdir -p "$templates"
unzip -joq Godot_v4.5.1-stable_export_templates.tpz 'templates/android_*.apk' -d "$templates"
: "${JAVA_HOME:?Set JAVA_HOME}" "${ANDROID_HOME:?Set ANDROID_HOME}"
if [[ ! -s "$tools_dir/debug.keystore" ]]; then      # a throwaway key, for test builds only
  keytool -genkeypair -keystore "$tools_dir/debug.keystore" -storepass android -alias androiddebugkey -keypass android -keyalg RSA -validity 9999 -dname "CN=Android Debug,O=Android,C=US"
fi
config="$HOME/.config/godot/editor_settings-4.5.tres"
mkdir -p "$(dirname "$config")"
if [[ ! -e $config ]]; then
  cat > "$config" <<SETTINGS
[gd_resource type="EditorSettings" format=3]
[resource]
export/android/java_sdk_path = "$JAVA_HOME"
export/android/android_sdk_path = "$ANDROID_HOME"
export/android/debug_keystore = "$tools_dir/debug.keystore"
export/android/debug_keystore_user = "androiddebugkey"
export/android/debug_keystore_pass = "android"
SETTINGS
fi
fi
"$tools_dir/godot" --version
