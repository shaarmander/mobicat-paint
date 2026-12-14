#!/usr/bin/env bash
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
./mobicat-paint 448 "$tmp/first.ppm" < Swatches.paint
./mobicat-paint 448 "$tmp/second.ppm" < Swatches.paint
cmp "$tmp/first.ppm" "$tmp/second.ppm"
echo "Repeatability passed"
head -n 1 Swatches.paint | ./mobicat-paint 256 "$tmp/blank.ppm"
printf 'brush 0 1.8 1 0 .35 .2 1\nfafaab 100 123 123 70 412 818 80\n' | ./mobicat-paint 256 "$tmp/zero.ppm"
cmp "$tmp/zero.ppm" "$tmp/blank.ppm"
echo "Unloaded brush on bare canvas passed"
for delay in 0 500; do
  ./mobicat-paint 360 "$tmp/wet$delay.ppm" 2> "$tmp/report$delay" <<PAINT
brush 2.5 0 1 0 .1 0 1
253554 100 360 100 170 360 900 180
rest $delay
brush 0 1.9 1 0 .3 .2 1
ff0000 100 250 500 120 800 500 120
PAINT
done
awk '{for(i=1;i<=NF;i++) if($i=="pickup") print $(i+1)}' "$tmp/report0" "$tmp/report500" | awk 'NR==1{a=$1}END{print "Wet transfer",a,"Dried transfer",$1;exit !(NR==2 && a>10 && $1<a*0.0001)}'
if cmp -s "$tmp/wet0.ppm" "$tmp/wet500.ppm"; then exit 1; fi
echo "Wet vs dry pickup passed"
if echo 'ffffff 40 1 5 60' | ./mobicat-paint 360 "$tmp/invalid.ppm" 2>/dev/null; then exit 1; fi
echo "Invalid path rejected"
# The same paths should transfer more at low yield and high mobility.
for m in '0 1 0 0' '1 0 1 1'; do
  key=${m:0:1}
  ./mobicat-paint 360 "$tmp/flow$key.ppm" 2>"$tmp/flow$key.log" <<PAINT
medium $m
brush 1.5 .7 1 0 .3 .42 1
fcce24 95 160 180 75 500 200 135 770 540 86
134677 95 510 500 90 510 120 115
PAINT
done
awk '{for(i=1;i<=NF;i++) if($i=="levelled")print $(i+1)}' "$tmp/flow0.log" "$tmp/flow1.log" | awk 'NR==1{a=$1}END{print "Levelling disabled",a,"active",$1;exit !(NR==2 && a==0 && $1>0)}'
# Isolate each parameter. Keep seed, geometry and brush settings fixed.
for item in '.6 .2 .4 .7' '0 .2 .4 .7' '.6 1 .4 .7' '.6 .2 1 .7' '.6 .2 .4 0'; do
  { echo "medium $item"; cat Swatches.paint; } | ./mobicat-paint 320 "$tmp/m$item.ppm" 2>"$tmp/m$item.log"
done
test "$(sha256sum "$tmp"/m*.ppm | cut -d' ' -f1 | sort -u | wc -l)" = 5
echo 'All four controls affect deposition'
if echo 'medium 1.5 0 0 1' | ./mobicat-paint 256 "$tmp/bad.ppm" 2>/dev/null; then exit 1; fi
echo 'Invalid medium rejected'
# Enter, flex and leave the canvas with the same 320 fibers.
./mobicat-paint 400 "$tmp/motion.ppm" trace < Motion.paint 2>"$tmp/physical" | awk '
NF==8 && $1==2 {if($2==0)start=$5; if($5>maximum) maximum=$5; finish=$5; frames++}
END{print "Initial, maximum and final contact",start,maximum,finish;exit !(frames==561 && start==0 && maximum>260 && finish==0)}'
awk 'NR==1{print "Peak segment strain",$NF;exit !($NF<.001)}' "$tmp/physical"
# Raise the entire ferrule away from the canvas. No bristles may deposit.
echo 'handle cb5020 100 60 150 500 200 0 10 0 850 500 200 0 10 10' | ./mobicat-paint 256 "$tmp/air.ppm"
cmp "$tmp/air.ppm" "$tmp/blank.ppm"
# Brush water should selectively reactivate dried washes.
for material in oil acrylic watercolor gouache; do
 for water in 0 1; do
 ./mobicat-paint 320 "$tmp/$material-$water.ppm" still "$material" 2>"$tmp/log" <<PAINT
brush 2.4 0 .8 0 .26 .1 1
12689a 95 440 170 130 440 830 130
rest 900
water $water
brush 0 1.85 1 0 .3 .05 1
ffffff 95 300 500 120 860 500 120
PAINT
 awk -v m="$material" -v s="$water" 'NR==2{for(i=1;i<=NF;i++)if($i=="pickup"){x=$(i+1); print m,s,"pickup",x;if((s==1 && (m=="gouache" || m=="watercolor"))?x<1:x>.001)exit 1}}' "$tmp/log"
 done
done
echo 'fibers 2048
handle ab4021 99 130 100 350 93 0 12 0 300 550 93 10 10 0' | ./mobicat-paint 360 "$tmp/dense.ppm" 2>"$tmp/dense.log"
grep 'peak-fibers 2048' "$tmp/dense.log"
