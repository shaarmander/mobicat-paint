#!/usr/bin/env bash
set -euo pipefail
mkdir -p plates
for name in oil acrylic gouache watercolor; do
 case $name in
 oil) file=Warmth.png; title='Oil'; note='Raised ridges and slow drying';;
 acrylic) file=acrylic.png; title='Acrylic'; note='Fast setting and crisp overlaps';;
 gouache) file=gouache.png; title='Gouache'; note='Matte layers that lift when damp';;
 watercolor) file=Paper.png; title='Watercolor'; note='Transparent washes on light paper';;
 esac
 sed '1d' Motion.paint | ./mobicat-paint 720 "plates/$name.ppm" still "$name"
 convert "$file" -resize 840x840 -background '#f7f4ec' -gravity south -splice 0x120 -gravity northwest -fill '#192b35' -font DejaVu-Serif -pointsize 47 -annotate +0+850 "$title" -font DejaVu-Sans -pointsize 26 -annotate +0+912 "$note" "plates/$name.png"
 convert "plates/$name.ppm" -crop 690x420+15+150 +repage -gravity south -background '#f7f4ec' -splice 0x84 -gravity northwest -font DejaVu-Serif -pointsize 36 -fill '#192b35' -annotate +0+429 "$title" "plates/$name-c.png"
done
for suffix in '' '-c'; do
 montage plates/{oil,acrylic,gouache,watercolor}"$suffix.png" -background '#f7f4ec' -tile 2x2 -geometry +16+10 -quality 96 "plates/grid$suffix.jpg"
done
convert plates/grid.jpg -bordercolor '#f7f4ec' -border 20x26 -quality 96 Four-Paints.jpg
convert plates/grid-c.jpg -bordercolor '#f7f4ec' -border 16x20 -quality 96 Four-Strokes.jpg
