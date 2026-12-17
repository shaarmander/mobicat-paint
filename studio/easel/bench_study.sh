#!/usr/bin/env bash
# From a prepared studio work directory. This optional close camera needs Blender.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
if [[ ! -f bench-view.png || ! -f bench-view.json ]];then
  SAMPLES=30 blender -b --python-exit-code 1 -P "$src/bench_view.py" -- "$PWD"
fi
PYTHONPATH="$src/../.." python - <<'PY'
import json,numpy as np
from pathlib import Path
from PIL import Image
from studio.easel.schedule import project
cfg=json.loads(Path('bench-view.json').read_text())
np.savetxt('bench.matrix',np.r_[project(cfg['tray']),cfg['eye']])
with Image.open('bench-view.png') as im:
    assert im.size==(1600,900)
    Path('bench.rgb').write_bytes(im.convert('RGB').tobytes())
PY
g++ -std=c++17 -O3 -march=native -ffast-math "$src/bench_study.cpp" -o bench-study
./bench-study | ffmpeg -v error -y -nostdin -f rawvideo -s 1600x900 -r 24 -pix_fmt rgb24 -i - \
  -an -c:v libx264 -preset veryfast -crf 15 -pix_fmt yuv420p -movflags +faststart Palette.mp4
