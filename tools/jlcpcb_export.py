#!/usr/bin/env python3
"""Write the JLCPCB PCBA order files (Gerber zip, BOM, CPL) of a board and check the CPL against JLCPCB's land patterns.

Run with the Python bundled with KiCad 9 (it provides pcbnew), from the repository root:

    jlcpcb_export.py [board.kicad_pcb] [--table=tools/jlcpcb_table.py] [--out=DIR] [--zip=NAME] [--lands=DIR]

Without arguments it reads the only *.kicad_pcb in the current folder and tools/jlcpcb_table.py, so that a
repository can tell its readers to run "python3 tools/jlcpcb_export.py". --out, --zip and --lands default to OUT, ZIP
and LANDS of the table, else production, gerber_jlcpcb.zip and no CPL check.

Writes to --out: gerber/ (emptied first), the zip of it, bom_jlcpcb.csv, cpl_jlcpcb.csv and, with --lands,
cpl_check.txt. The last line printed is a one-line summary. Exit status 1 when a part has no LCSC number or fails the
CPL check, or a land pattern is missing.

Gerber and drill files follow JLCPCB's guide for KiCad: Protel filename extensions, soldermask subtracted from the
silkscreen, Excellon drill files in mm (decimal), plated and non-plated holes in separate files, and a drill map.

Parts: footprints that are board-only (mounting holes, logos) or DNP are left out. A part goes in the BOM unless it
is excluded from the BOM, and in the CPL unless it is also excluded from the position files. Every part in the BOM
needs the LCSC part number in its "LCSC" field. BOM rows group the parts by (comment, footprint, LCSC); the comment
is the value, or COMMENT[LCSC] when the value names something JLCPCB does not supply.

CPL: JLCPCB places each part with its own land pattern (the EasyEDA footprint of the LCSC part), whose 0 deg and
origin can differ from the KiCad footprint. The table gives, per LCSC part, the rotation to add and the JLCPCB origin
in KiCad footprint coordinates (find them with jlc_fit.py). With --lands, the land pattern of every part
(<lands>/<LCSC>.kicad_mod, fetched with easyeda2kicad and renamed to the LCSC number) is placed as the CPL says and
compared with the board:
  - pad centres, each board pad with the nearest land pad of the same number (PADMAP renames the board's numbers;
    NEAREST parts are compared with the nearest land pad of any number): a wrong rotation or origin moves them by a
    pin pitch or more; the sets of pad numbers must agree, except for NEAREST parts;
  - courtyard centres: a one-row connector turned by 180 deg still has its pads on the board pads, but its housing
    is not centred on the pin row, so its courtyard centre moves.
Both must be within 0.4 mm, or LIMIT[LCSC] (give the reason in the table). Then check the placement preview when
ordering anyway.

The table is a Python file of the project. It defines
  CORRECTION = {LCSC: (rotation to add [deg, CCW], (x, y) of the JLCPCB origin in KiCad footprint coordinates [mm])}
  COMMENT = {LCSC: text}                        BOM comment instead of the value                          (optional)
  PADMAP = {LCSC: {KiCad pad: land pad}}        where the land pattern numbers the pads otherwise         (optional)
  NEAREST = {LCSC, ...}                         pads that repeat numbers or are numbered otherwise         (optional)
  LIMIT = {LCSC: mm}                            CPL check limit instead of 0.4 mm                          (optional)
  OUT, ZIP, LANDS                               defaults of --out, --zip and --lands                       (optional)
Parts not in CORRECTION are placed as KiCad has them.
"""
import csv
import math
import os
import re
import runpy
import shutil
import subprocess
import sys
import zipfile

import pcbnew

KICAD_CLI = os.environ.get('KICAD_CLI', '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
DEFAULT_LIMIT = 0.4   # mm, for the pad and courtyard centres
GERBER_LAYERS = ['F.Cu', 'B.Cu', 'F.Paste', 'B.Paste', 'F.Silkscreen', 'B.Silkscreen', 'F.Mask', 'B.Mask',
                 'Edge.Cuts']
T = pcbnew.ToMM


def lcsc(fp):
    return fp.GetFieldText('LCSC') if fp.HasFieldByName('LCSC') else ''


def natural(ref):
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', ref)]


def parts(board):
    """[(footprint, in BOM, in CPL)] in natural reference order, without board-only and DNP footprints."""
    out = []
    for fp in sorted(board.GetFootprints(), key=lambda f: natural(f.GetReference())):
        attr = fp.GetAttributes()
        if attr & (pcbnew.FP_BOARD_ONLY | pcbnew.FP_DNP):
            continue
        in_bom = not attr & pcbnew.FP_EXCLUDE_FROM_BOM
        out.append((fp, in_bom, in_bom and not attr & pcbnew.FP_EXCLUDE_FROM_POS_FILES))
    return out


def cpl_row(fp, correction):
    """[ref, x, y, side, angle] for JLCPCB: the KiCad position moved to the JLCPCB origin, Y up (Gerber)."""
    rot, (dx, dy) = correction.get(lcsc(fp), (0, (0, 0)))
    a = math.radians(fp.GetOrientationDegrees())
    x = T(fp.GetPosition().x) + dx * math.cos(a) + dy * math.sin(a)
    y = T(fp.GetPosition().y) - dx * math.sin(a) + dy * math.cos(a)
    side = 'Bottom' if fp.IsFlipped() else 'Top'
    angle = (fp.GetOrientationDegrees() + rot) % 360
    return [fp.GetReference(), x, -y, side, angle]


def courtyard_centre(fp):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            bb = g.GetBoundingBox()
            xs += [T(bb.GetLeft()), T(bb.GetRight())]
            ys += [T(bb.GetTop()), T(bb.GetBottom())]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2) if xs else None


def check_part(fp, row, lands, padmap, nearest):
    """Place the land pattern as the CPL row says; return (pad error, courtyard error, note) in mm."""
    code = lcsc(fp)
    if not os.path.exists(os.path.join(lands, code + '.kicad_mod')):
        return None, None, 'no land pattern ' + code
    land = pcbnew.FootprintLoad(lands, code)
    land.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(row[1]), pcbnew.FromMM(-row[2])))
    land.SetOrientationDegrees(row[4])
    if fp.IsFlipped():
        return None, None, 'bottom side: not handled'
    rename = padmap.get(code, {})
    board_pads = [(rename.get(p.GetNumber(), p.GetNumber()), p.GetPosition()) for p in fp.Pads() if p.GetNumber()]
    land_pads = [(p.GetNumber(), p.GetPosition()) for p in land.Pads() if p.GetNumber()]
    if not board_pads or not land_pads:
        return None, None, 'no numbered pads'
    if code not in nearest and {n for n, _ in board_pads} != {n for n, _ in land_pads}:
        return None, None, 'pad numbers differ: board %s, land pattern %s' % (
            sorted({n for n, _ in board_pads}), sorted({n for n, _ in land_pads}))
    pad_err = max(min(math.hypot(T(q.x - lq.x), T(q.y - lq.y))
                      for ln, lq in land_pads if code in nearest or ln == n) for n, q in board_pads)
    cb, cl = courtyard_centre(fp), courtyard_centre(land)
    if cb is None or cl is None:
        return pad_err, None, 'no courtyard'
    return pad_err, math.hypot(cb[0] - cl[0], cb[1] - cl[1]), ''


def run(args):
    r = subprocess.run([KICAD_CLI] + args, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit('kicad-cli failed: %s\n%s' % (' '.join(args), r.stdout + r.stderr))


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    opt = dict((a[2:].split('=', 1) + [''])[:2] for a in argv if a.startswith('--'))
    boards = args or [f for f in sorted(os.listdir('.')) if f.endswith('.kicad_pcb')]
    table_path = opt.get('table') or os.path.join('tools', 'jlcpcb_table.py')
    if len(boards) != 1 or not os.path.exists(table_path):
        sys.exit(__doc__ + '\nboard: %s, table: %s' % (boards or 'none', table_path))
    path = boards[0]
    table = runpy.run_path(table_path)
    correction = table['CORRECTION']
    comment = table.get('COMMENT', {})
    padmap = table.get('PADMAP', {})
    nearest = set(table.get('NEAREST', ()))
    limit = table.get('LIMIT', {})
    out = opt.get('out') or table.get('OUT', 'production')
    zip_name = opt.get('zip') or table.get('ZIP', 'gerber_jlcpcb.zip')
    lands = opt.get('lands') or table.get('LANDS', '')
    if lands and not os.path.isdir(lands):
        sys.exit('no land pattern folder %s' % lands)
    board = pcbnew.LoadBoard(path)

    # Gerber and drill
    gerber = os.path.join(out, 'gerber')
    if os.path.isdir(gerber):
        shutil.rmtree(gerber)
    os.makedirs(gerber)
    run(['pcb', 'export', 'gerbers', '--layers', ','.join(GERBER_LAYERS), '--subtract-soldermask',
         '-o', gerber + os.sep, path])
    run(['pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm', '--excellon-zeros-format',
         'decimal', '--excellon-separate-th', '--generate-map', '--map-format', 'gerberx2', '-o', gerber + os.sep, path])
    with zipfile.ZipFile(os.path.join(out, zip_name), 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(os.listdir(gerber)):
            z.write(os.path.join(gerber, name), name)

    # BOM and CPL
    bom, cpl, problems = {}, [], []
    for fp, in_bom, in_cpl in parts(board):
        if not in_bom:
            continue
        code = lcsc(fp)
        if not code:
            problems.append('%s: no LCSC number' % fp.GetReference())
            continue
        key = (comment.get(code, fp.GetValue()), str(fp.GetFPID().GetLibItemName()), code)
        bom.setdefault(key, []).append(fp.GetReference())
        if in_cpl:
            cpl.append((fp, cpl_row(fp, correction)))
    with open(os.path.join(out, 'bom_jlcpcb.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for (value, footprint, code), refs in sorted(bom.items(), key=lambda kv: natural(kv[1][0])):
            w.writerow([value, ','.join(refs), footprint, code])
    with open(os.path.join(out, 'cpl_jlcpcb.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for fp, (ref, x, y, side, angle) in cpl:
            w.writerow([ref, '%.4fmm' % x, '%.4fmm' % y, side, '%g' % angle])

    # CPL check
    if lands:
        lines = ['%-4s %-10s %8s  %-28s  %5s  %s' % ('ref', 'LCSC', 'rotation', 'pad / courtyard centre error',
                                                     'limit', 'result')]
        worst = [0.0, 0.0]
        for fp, row in cpl:
            code = lcsc(fp)
            lim = limit.get(code, DEFAULT_LIMIT)
            pad_err, crt_err, note = check_part(fp, row, lands, padmap, nearest)
            ok = pad_err is not None and crt_err is not None and pad_err <= lim and crt_err <= lim
            if pad_err is not None:
                worst[0] = max(worst[0], pad_err)
            if crt_err is not None:
                worst[1] = max(worst[1], crt_err)
            if not ok:
                problems.append('%s: CPL check failed (%s)' % (
                    row[0], note or 'pad %.3f / courtyard %.3f mm, limit %.1f mm' % (pad_err, crt_err, lim)))
            lines.append('%-4s %-10s %8g  %-28s  %5.1f  %s' % (
                row[0], code, row[4], '%.3f / %.3f mm' % (pad_err, crt_err) if crt_err is not None else note,
                lim, 'OK' if ok else 'NG'))
        report = '\n'.join(lines) + '\n'
        with open(os.path.join(out, 'cpl_check.txt'), 'w') as f:
            f.write(report)
        print(report)
        summary = 'CPL check: %d parts, largest error pad %.3f / courtyard %.3f mm' % (len(cpl), worst[0], worst[1])
    else:
        if os.path.exists(os.path.join(out, 'cpl_check.txt')):   # a report of an earlier run would look current
            os.remove(os.path.join(out, 'cpl_check.txt'))
        summary = 'CPL check skipped (no --lands)'
    if problems:
        print('\n'.join(problems))
    print('BOM %d lines, CPL %d parts -> %s; %s%s' % (len(bom), len(cpl), out, summary,
                                                      '; NG %d' % len(problems) if problems else ''))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
