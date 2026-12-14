#!/usr/bin/env bash
set -euo pipefail
g++ -std=c++17 -O3 camera.cpp -l:libcairo.so.2 -o camera
./mobicat-paint 800 sample.ppm record < Motion.paint | ./camera | ffmpeg -v error -y -f rawvideo -pix_fmt bgr0 -s 1000x1000 -r 24 -i - -c:v libx264 -preset veryfast -threads 4 -pix_fmt yuv420p -crf 16 -movflags faststart Contact.mp4
