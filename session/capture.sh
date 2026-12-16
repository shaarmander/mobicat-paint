set -eo pipefail
export OMP_NUM_THREADS=5
for f in "$@";do
./$f 2>$f.log |ffmpeg -nostdin -y -v error -f rawvideo -s 1080x1920 -r 30 -pix_fmt yuv420p -i - -c:v libx264 -threads 4 -preset veryfast -crf 15 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -g 30 $f.mp4
tail -2 $f.log
done
