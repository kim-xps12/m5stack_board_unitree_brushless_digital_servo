#!/bin/bash
# Every check of the KiCad project; run from anywhere after each change. Reports go to production/checks/.
# Exit status 1 when a check fails.
#
#   tools/check_all.sh
#
# KICAD_CLI and KICAD_PYTHON override the KiCad 9 paths (default: the macOS application bundle).
# The check scripts are in the author's harness (skills pcb-layout and pcb-circuit-design, scripts/), not in this
# repository; PCB_HARNESS overrides its folder. This repository keeps only its own tables (tools/checks/pin_spec.py).
set -u
cd "$(dirname "$0")/.."
N=m5stack_board_unitree_brushless_digital_servo
KC=${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}
PY=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
HARNESS=${PCB_HARNESS:-$HOME/Projects/fff-robot-design-harness}
L=$HARNESS/skills/pcb-layout/scripts
C=$HARNESS/skills/pcb-circuit-design/scripts
[ -f "$L/fillcheck.py" ] && [ -f "$C/pincheck.py" ] ||
    { echo "the check scripts are not found in $HARNESS (set PCB_HARNESS)"; exit 1; }
OUT=production/checks
LANDS=work/jlc_land_patterns.pretty   # JLCPCB (EasyEDA) land patterns, not in git (work/README.md)
mkdir -p "$OUT"
fail=0
quiet() { grep -v "wxApp\|memory leak\|assert\|Debug"; }
check() {   # check <name> <script> [args...]: run a pcbnew check, keep its report, fail on a nonzero exit
    local name=$1; shift
    "$PY" "$@" > "$OUT/$name.txt" 2>&1
    local st=$?
    quiet < "$OUT/$name.txt"
    [ $st = 0 ] || fail=1
}

echo "== DRC (with schematic parity)"
$KC pcb drc --schematic-parity --severity-all --exit-code-violations -o "$OUT/drc.rpt" $N.kicad_pcb >/dev/null 2>&1 || fail=1
grep "^\*\* Found" "$OUT/drc.rpt"

echo "== ERC"
$KC sch erc --severity-all --exit-code-violations -o "$OUT/erc.rpt" $N.kicad_sch >/dev/null 2>&1 || fail=1
grep "ERC" "$OUT/erc.rpt" | tail -1

echo "== pin assignment of every part (schematic and board), LCSC, connector labels (tools/checks/pin_spec.py)"
check pincheck "$C/pincheck.py" $N.kicad_pcb $N.kicad_sch --spec=tools/checks/pin_spec.py

echo "== zone fills saved = fresh refill"
check fillcheck "$L/fillcheck.py" $N.kicad_pcb

echo "== thin pour strips between a zone outline and other nets' items"
check slivercheck "$L/slivercheck.py" $N.kicad_pcb

echo "== GND vias bulging into other nets' pour clearance"
check viacheck "$L/viacheck.py" $N.kicad_pcb

echo "== copper other than GND within 3.5 mm of the mounting holes"
check holecheck tools/checks/holecheck.py $N.kicad_pcb

echo "== JLCPCB order files (production/) and CPL check against the land patterns (tools/jlcpcb_table.py)"
# The CPL check needs the land patterns in work/ (not in git); without them the order files are still written.
# Land pattern differences (hand-soldering pads, a wider lead span) shift pads by up to 0.3 mm; a wrong rotation or
# origin moves them by a pin pitch (0.9 mm or more). The pads of an inline connector also match when it is turned by
# 180 degrees; its off-centre body does not, so the courtyard centres are compared too.
if [ -d "$LANDS" ]; then lands=--lands=$LANDS; else lands=; echo "   (CPL check skipped: $LANDS not present)"; fi
"$PY" tools/jlcpcb_export.py $lands > "$OUT/export.txt" 2>&1 || fail=1
quiet < "$OUT/export.txt" | grep -Ev "^ref | OK$|^$"   # the parts that are not OK, and the summary

if [ $fail = 0 ]; then echo "== ALL OK"; else echo "== NG (reports in $OUT/)"; fi
exit $fail
