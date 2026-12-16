#!/usr/bin/env bash
# Run in session after generating an easel or clean film.
set -eu
src="$(cd "$(dirname "$0")" && pwd)"
bash "$src/bake.sh"
PAINT_DIR="$PWD/surfaces" SIZE=100 SAMPLES=52 VIEWS="${VIEWS:-none}" PACK=1 blender -b --factory-startup --python-exit-code 1 --python "$src/bar.py"
