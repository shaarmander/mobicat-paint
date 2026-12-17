#!/usr/bin/env bash
# Run from the matching Studio.mp4 working directory.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
dest=$(realpath -m "${1:-field}")
mkdir -p "$dest"
if [[ ! -f "$dest/field.png" || ! -f "$dest/field.json" || "$src/../easel/easel.py" -nt "$dest/field.png" ]]; then
  blender -b -t 5 --python-exit-code 1 -P "$src/easel.py" -- "$dest"
fi
python "$src/prepare.py" "$dest"
g++ -O3 -std=c++17 -fopenmp -ffast-math -march=native "$src/field.cpp" -o "$dest/stage"
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-3}
ffmpeg -nostdin -v error -threads 2 -i Studio.mp4 -an -pix_fmt yuv420p -f rawvideo - |
  "$dest/stage" "$dest" |
  ffmpeg -nostdin -y -v error -stats -f rawvideo -s 1080x1920 -r 24 -pix_fmt yuva420p -i - \
    -an -c:v libvpx-vp9 -deadline realtime -row-mt 1 -cpu-used 5 -threads 5 -tile-columns 2 \
    -g 48 -auto-alt-ref 0 -crf 17 -b:v 0 -colorspace bt709 -pix_fmt yuva420p "$dest/Easel.webm"
python "$src/check.py" "$dest"
python "$src/pack.py" "$dest"
