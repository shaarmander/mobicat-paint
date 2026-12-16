#!/usr/bin/env bash
# Run in the render directory after generating the paint patches.
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS="${OMP_NUM_THREADS:-5}"
mode="${1:-easel}"
case "$mode" in
 easel) title=Amberlight ;;
 clean) title=Amberlight-Clean ;;
 *) echo 'Use easel or clean' >&2; exit 2 ;;
esac
python "$src/schedule.py" "$mode"
python "$src/midnight.py"
g++ -O3 -ffast-math -std=c++17 -fopenmp -march=native "$src/exposures.cpp" -o exposures
function emit_contacts(){
 if [[ "$mode" == easel ]]; then
   ffmpeg -nostdin -v error -threads 2 -i micro.mp4 -pix_fmt yuv420p -f rawvideo -
 fi
}
emit_contacts | ./exposures | ffmpeg -nostdin -y -v error -stats_period 3 -progress "$title.progress" \
 -f rawvideo -pix_fmt yuv420p -s 1080x1920 -r 24 -i - -i midnight.wav \
 -filter_complex_threads 2 -filter_complex '[0:v]split=2[full][phone];[phone]scale=540:960:flags=lanczos[low]' \
 -map '[full]' -map 1:a -c:v libx264 -threads 4 -pix_fmt yuv420p -preset veryfast -crf 16 -profile:v high -g 60 -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a aac -b:a 192k -movflags +faststart "$title.mp4" \
 -map '[low]' -map 1:a -c:v libx264 -threads 2 -pix_fmt yuv420p -preset veryfast -crf 18 -maxrate 1400k -bufsize 2200k -g 60 -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a aac -b:a 128k -movflags +faststart "$title-Mobile.mp4"
cp closing.txt "$title.closing"
cp exposures.txt "$title.frames"
cp inserts.json "$title.inserts.json"
python "$src/check.py" "$title"
if [[ "$mode" == easel ]]; then python "$src/inspect_oil.py"; fi
