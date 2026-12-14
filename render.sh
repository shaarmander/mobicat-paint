#!/usr/bin/env bash
set -euo pipefail
size="${1:-1440}"
material="${2:-oil}"
case $material in
 oil) score=Drowsy; out=Warmth;;
 watercolor) score=Paper; out=Paper;;
 gouache|acrylic) score=Drowsy; out="$material";;
 *) echo 'Select oil, acrylic, gouache or watercolor';exit 1;;
esac
./mobicat-paint "$size" "$out.ppm" video "$material" < "$score.paint" | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s "${size}x${size}" -r 24 -i - -pix_fmt yuv420p -c:v libx264 -threads 6 -crf 15 -preset veryfast -movflags +faststart "$out.mp4"
convert "$out.ppm" "$out.png"
