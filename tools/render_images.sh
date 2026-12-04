#!/bin/bash
# Screenshots of the schematic, the copper and the 3D model, and the README images.
#
#   tools/render_images.sh            # screenshots -> production/images/ (README images -> production/images/readme/)
#   tools/render_images.sh --readme   # also copy the README images whose content changed into docs/
#
# Needs KiCad 9 (kicad-cli and its bundled Python), rsvg-convert, ImageMagick 7 (magick), pdftoppm (poppler) and a
# font with Japanese glyphs for the dimension drawing (Hiragino Sans on macOS).
# The oblique 3D views are tilted 30 degrees from the top so that the silkscreen reads naturally.
set -eu
cd "$(dirname "$0")/.."
[ -d /opt/homebrew/bin ] && PATH=/opt/homebrew/bin:$PATH
ROOT=$PWD
N=m5stack_board_unitree_brushless_digital_servo
KC=${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}
PY=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
HARNESS=${PCB_HARNESS:-$HOME/Projects/fff-robot-design-harness}   # the author's harness (render_dimensions.py)
OUT=$ROOT/production/images
mkdir -p "$OUT/readme"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
cd "$OUT"

svg() { $KC pcb export svg --mode-single --page-size-mode 2 --exclude-drawing-sheet --drill-shape-opt 2 "$@" "$ROOT/$N.kicad_pcb" >/dev/null 2>&1; }
render() { $KC pcb render --width 2000 --height 1400 --quality high --background opaque --floor "$@" "$ROOT/$N.kicad_pcb" >/dev/null 2>&1; }

# schematic
$KC sch export pdf -o "$TMP/sch.pdf" "$ROOT/$N.kicad_sch" >/dev/null 2>&1
pdftoppm -r 200 -png -singlefile "$TMP/sch.pdf" 1_schematic
# copper: front with silkscreen; back seen through the board, with the 3.5 mm screw circles of the mounting holes
svg -l F.Cu,F.Silkscreen,Edge.Cuts -o "$TMP/f.svg"
svg -l B.Cu,Edge.Cuts -o "$TMP/b.svg"
rsvg-convert -w 2000 -b '#001023' "$TMP/f.svg" -o 2_pcb_front.png
rsvg-convert -w 2000 -b '#001023' "$TMP/b.svg" -o "$TMP/b.png"
circles=()
for c in "200,200" "1800,200" "200,1200" "1800,1200"; do   # hole centres at 40 px/mm (5 mm from the edges)
    x=${c%,*}; y=${c#*,}
    circles+=(-draw "stroke-dasharray 14 10 circle $x,$y $((x + 140)),$y")
done
magick "$TMP/b.png" -fill none -stroke '#ffd400' -strokewidth 5 "${circles[@]}" 3_pcb_back_through.png
# 3D: top, oblique from four sides (tilt 30 degrees), bottom
render --side top -o 4_3d_top.png
render --side top --rotate 330,0,345 --zoom 0.9 -o 5_3d_iso_front.png
render --side top --rotate 330,0,60 --zoom 0.9 -o 6_3d_iso_left.png
render --side top --rotate 330,0,300 --zoom 0.9 -o 7_3d_iso_right.png
render --side top --rotate 330,0,160 --zoom 0.9 -o 8_3d_iso_back.png
render --side bottom -o 9_3d_bottom.png

# README images (docs/). The 3D renders vary slightly from run to run, so --readme copies an image only when
# some pixel differs by more than 20 %.
cd readme
magick ../5_3d_iso_front.png -crop 1540x1140+200+120 +repage -resize 1200x unitree_3d.png
magick ../4_3d_top.png -crop 1430x1025+280+175 +repage -resize 1100x unitree_3d_top.png
pdftoppm -r 150 -png -singlefile "$TMP/sch.pdf" unitree_schematic
# dimension drawing: outline, corner radius, mounting holes MH1-MH4, read from the board (harness skill pcb-layout)
"$PY" "$HARNESS/skills/pcb-layout/scripts/render_dimensions.py" "$ROOT/$N.kicad_pcb" --prefix=MH --out=unitree_layout.png >"$TMP/dim.log" 2>&1 ||
    { grep -v "wxApp\|Debug" "$TMP/dim.log"; exit 1; }

echo "screenshots: $OUT"
if [ "${1:-}" = "--readme" ]; then
    for f in unitree_3d unitree_3d_top unitree_schematic unitree_layout; do
        old=$ROOT/docs/$f.png
        if [ -f "$old" ] && [ "$(magick identify -format %wx%h "$old")" = "$(magick identify -format %wx%h $f.png)" ] &&
           [ "$(magick compare -metric AE -fuzz 20% "$old" $f.png null: 2>&1 | cut -d' ' -f1)" = "0" ]; then
            echo "docs/$f.png: unchanged"
        else
            cp $f.png "$old"; echo "docs/$f.png: updated"
        fi
    done
fi
