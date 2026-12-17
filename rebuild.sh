#!/usr/bin/env bash
# Keep generated files out of the sources and separate the two presets.
set -euo pipefail
base=$(cd "$(dirname "$0")" && pwd)
style=wet
mode=
name=amberlight
custom=0
args=()
while (($#)); do
  case "$1" in
    --style) style=$2; shift 2 ;;
    --input) custom=1; input=$(realpath "$2"); name=$(basename "$input" .json); args+=(--input "$input"); shift 2 ;;
    --budget) args+=("$1" "$2"); shift 2 ;;
    --physical) shift ;; # Accepted for scripts from the preview build.
    --atelier) export MOBICAT_ATELIER=1 MOBICAT_CROSSFLOW=1; shift ;;
    --strict|--preserve-order) args+=("$1"); shift ;;
    plan|still|clean|studio|easel|portrait|robot) mode=$1; shift ;;
    *) echo "Usage: bash rebuild.sh [plan|still|clean|studio|easel|portrait|robot] [--input drawing.json] [--style wet|layered] [--budget N] [--strict] [--atelier]" >&2; exit 2 ;;
  esac
done
case "$style" in wet|layered) ;; *) echo "Choose wet or layered" >&2; exit 2 ;; esac
mode=${mode:-studio}
if [[ "$mode" == easel ]]; then mode=studio; fi
if ((custom)) && [[ "$mode" == robot || "$mode" == portrait ]]; then
  echo "Use studio or clean for custom paintings." >&2
  exit 2
fi
export MOBICAT_STYLE="$style" MOBICAT_MODE="$mode" PYTHONPATH="$base" OPENBLAS_NUM_THREADS=1
if [[ "$mode" == still ]]; then export MOBICAT_MODE=clean; fi
make -j2 -C "$base" studio14
work="$base/work-$name-$style"
mkdir -p "$work"
cp -R "$base/session/." "$work/"
cd "$work"
echo "Output $work"
python plan.py "${args[@]}"
if [[ "$mode" == plan ]]; then exit 0; fi
bash build.sh
bash sim.sh
python measure.py . >material.json
if [[ "$mode" == still ]]; then exit 0; fi
easel="$base/studio/easel"
if [[ "$mode" == studio ]]; then
  python direct.py
  if [[ -s settings.inc ]]; then
    bash "$easel/studio.sh"
    exit 0
  fi
  echo "No local multi-stroke passages. Rendering the brush-free cut."
  mode=clean
fi
if [[ "$mode" == clean ]]; then
  bash "$easel/roll.sh" clean
  python short.py clean
  cp Amberlight-Clean-Short.mp4 Studio.mp4
  exit 0
fi
python pose.py
python verify.py
python render.py
flags=(-std=c++17 -O3 -march=native -fopenmp)
g++ "${flags[@]}" micro.cpp -o micro
if [[ "$mode" == portrait ]]; then
  bash capture.sh micro
  bash "$easel/roll.sh" easel
  python compare_contacts.py
  python short.py
  exit 0
fi
g++ "${flags[@]}" film.cpp -o steady
bash capture.sh steady micro
python sound.py
bash export.sh
