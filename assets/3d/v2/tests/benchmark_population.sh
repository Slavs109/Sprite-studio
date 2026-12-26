#!/usr/bin/env bash
# Usage: benchmark_population.sh MODEL.glb RESULT.json [LOD1.glb LOD2.glb] [benchmark flags]
set -euo pipefail
if [[ $# -lt 2 ]]; then
 echo "Usage: $0 MODEL.glb RESULT.json [LOD1.glb LOD2.glb] [--frames=80 --warmup=16 --counts=25,100,250,500 --mode=both --fps=60]" >&2; exit 2
fi
here="$(cd "$(dirname "$0")" && pwd)"
model="$(realpath "$1")"; result="$(realpath -m "$2")"; shift 2
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{models,cache,config,data,home} "$(dirname "$result")"
export XDG_CACHE_HOME="$tmp/cache" XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data" HOME="$tmp/home"
cp "$model" "$tmp/models/citizen.glb"
model_inputs=("$model")
if [[ ${1:-} == *.glb ]]; then
 [[ ${2:-} == *.glb ]] || { echo "Provide both LOD1 and LOD2" >&2; exit 2; }
 model_inputs+=("$(realpath "$1")" "$(realpath "$2")"); cp "$1" "$tmp/models/citizen_lod1.glb"; cp "$2" "$tmp/models/citizen_lod2.glb"; shift 2
fi
cp "$here/benchmark_population.gd" "$here/../exports/godot/addons/tiny_citizen/citizen_billboard.gd" "$tmp/"
printf '[application]\nconfig/name="Citizen Population Benchmark"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n' > "$tmp/project.godot"
"${GODOT:-godot}" --headless --editor --path "$tmp" --import
python3 "$here/run_with_peak_memory.py" "$result" "${GODOT:-godot}" --headless --path "$tmp" --script benchmark_population.gd -- "--output=$result" "$@"
python3 - "$result" "${model_inputs[@]}" <<'PYINPUTS'
import pathlib,json,hashlib,sys
result=pathlib.Path(sys.argv[1]); d=json.loads(result.read_text())
d["input_assets"]=[{"name":pathlib.Path(x).name,"sha256":hashlib.sha256(pathlib.Path(x).read_bytes()).hexdigest()} for x in sys.argv[2:]]
result.write_text(json.dumps(d,indent=2)+"\n")
PYINPUTS
