#!/bin/sh
set -eu
ffmpeg -nostdin -v error -xerror -y -i Mobicat-Oil-3C-3E.mp4 -vf 'scale=608:760:flags=lanczos,setsar=1' -c:v libx264 -threads 4 -pix_fmt yuv420p -preset fast -profile:v baseline -level:v 3.1 -tag:v avc1 -b:v 1220k -maxrate 1600k -bufsize 3200k -g 48 -c:a aac -b:a 96k -ar 44100 -ac 2 -movflags +faststart Mobicat-Oil-Mobile.mp4
for f in Mobicat-Oil*.mp4; do
 ffprobe -v error -show_entries stream=codec_name,profile,width,height,pix_fmt,nb_frames:format=duration,size -of compact "$f"
 ffmpeg -v error -xerror -i "$f" -f null -
done
