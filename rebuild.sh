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
    --strict|--preserve-order) args+=("$1"); shift ;;
    plan|still|clean|easel|robot) mode=$1; shift ;;
    *) echo "Usage: bash rebuild.sh [plan|still|clean|easel|robot] [--input drawing.json] [--style wet|layered] [--budget N] [--strict] [--preserve-order]" >&2; exit 2 ;;
  esac
done
case "$style" in wet|layered) ;; *) echo "Choose wet or layered" >&2; exit 2 ;; esac
if ((custom)); then
  mode=${mode:-clean}
  if [[ "$mode" == robot || "$mode" == easel ]]; then
    echo 'Custom drawings use plan, still or clean. The eight macro lenses require the portrait shot list.' >&2
    exit 2
  fi
else
  mode=${mode:-easel}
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
if [[ "$mode" == clean ]]; then
  bash "$easel/roll.sh" clean
  python short.py clean
  exit 0
fi
python pose.py
python verify.py
python render.py
flags=(-std=c++17 -O3 -march=native -fopenmp)
g++ "${flags[@]}" micro.cpp -o micro
if [[ "$mode" == easel ]]; then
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
