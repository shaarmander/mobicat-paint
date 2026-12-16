#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
python edit.py plate
python edit.py | ffmpeg -nostdin -y -v error -stats_period 4 -progress progress \
 -f rawvideo -pix_fmt yuv420p -s 1080x1920 -r 30 -i - -i mix.wav -i end.png \
 -filter_complex_threads 2 -filter_complex "
 [0:v]eq=contrast=1.017:saturation=1.041:brightness=0.004[base];[base][2:v]overlay=0:0:enable='gte(n,3492)',setpts=0.75*PTS,fps=30,trim=end_frame=2700,split=2[v][mob];
 [mob]scale=432:768:flags=lanczos[vm]" \
 -map '[v]' -map 1:a -af 'atempo=1.333333333,apad=whole_dur=90,atrim=end=90' -c:v libx264 -pix_fmt yuv420p -threads 4 -preset veryfast -crf 17 -g 60 -maxrate 8400k -bufsize 15500k -profile:v high -level:v 4.1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 160k -movflags +faststart Amberlight-Reel.mp4 \
 -map '[vm]' -map 1:a -af 'atempo=1.333333333,apad=whole_dur=90,atrim=end=90' -c:v libx264 -pix_fmt yuv420p -threads 3 -preset veryfast -crf 19 -g 60 -maxrate 563k -bufsize 940k -profile:v main -level:v 3.1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 80k -movflags +faststart Amberlight-Mobile.mp4
