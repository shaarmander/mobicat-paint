#!/usr/bin/env bash
# Run from a prepared wet or layered work folder.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
frames=$(cat duration.txt)
audio=midnight.wav
if [[ "$frames" == 990 ]]; then
  python "$src/midnight.py" short
  audio=short.wav
else
  python "$src/midnight.py" studio
fi
flags=(-std=c++17 -O3 -ffast-math -march=native -fopenmp)
g++ "${flags[@]}" -I. "$src/brush.cpp" -o studio-brush
g++ "${flags[@]}" "$src/exposures.cpp" -o studio-room
./studio-brush | ./studio-room studio "$frames" "$((frames-290))" | \
  ffmpeg -nostdin -y -v error -f rawvideo -pix_fmt yuv420p -s 1080x1920 -r 24 -i - \
    -i "$audio" -map 0:v -map 1:a -c:v libx264 -threads 5 -pix_fmt yuv420p \
    -preset veryfast -crf 15 -profile:v high -g 48 -colorspace bt709 -color_trc bt709 \
    -color_primaries bt709 -c:a aac -b:a 192k -movflags +faststart Studio.mp4
python "$src/check_studio.py"
