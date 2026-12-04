#!/usr/bin/env python3
"""Draw the dimension drawing of a board: outline, corner radius, mounting hole positions and diameter.

Run with the Python bundled with KiCad 9 (it provides pcbnew):

    render_dimensions.py board.kicad_pcb --out=docs/images/dimensions.png [--prefix=H] [--screw=M3]
                         [--width=2000] [--svg=dimensions.svg]

Every number is read from the board file, not typed in: the outline from the lines and arcs on Edge.Cuts (an
axis-aligned rectangle with four corner arcs of one radius, or with sharp corners), the holes from the pads of
the footprints whose reference starts with --prefix (four holes of one diameter on a rectangle). The holes are
placed by their distances from the board edges (first row), the outline by its width and height (second row);
the hole spacing is not dimensioned. Leaders give the corner radius and the hole diameter with the plating
(NPTH or PTH) and the screw: --screw, or the "_M<n>" of the hole footprint's name (MountingHole_3.2mm_M3 -> M3).
The front silkscreen is drawn in light grey so that the drawing shows which way up the board is.

Writes the PNG (--out, --width pixels wide) and, with --svg, keeps the SVG it is made from. Needs rsvg-convert
(librsvg; RSVG_CONVERT overrides its path) and a font with Japanese glyphs (Hiragino Sans on macOS).
Exit status 1 when the outline or the holes are not of the shapes above.
"""
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

import pcbnew

T = pcbnew.ToMM
FONT = "'Hiragino Sans', 'Hiragino Kaku Gothic ProN', 'Noto Sans CJK JP', sans-serif"
TOL = 1e-3   # mm: coordinates that are meant to be equal


class ShapeError(Exception):
    """The outline or the holes are not of a shape this drawing handles."""


def fmt(v):
    """A length as drawings print it: one decimal place, two when the value needs them."""
    return '%.1f' % v if abs(v * 10 - round(v * 10)) < 1e-6 else '%.2f' % v


def read_outline(board):
    """(X0, Y0, W, H, R) of the Edge.Cuts rectangle in board coordinates (mm, y down); R = 0 for sharp corners."""
    lines, arcs = [], []
    for d in board.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts:
            continue
        if d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            (x1, y1), (x2, y2) = (T(d.GetStart().x), T(d.GetStart().y)), (T(d.GetEnd().x), T(d.GetEnd().y))
            if abs(x1 - x2) > TOL and abs(y1 - y2) > TOL:
                raise ShapeError('Edge.Cuts: a line is neither horizontal nor vertical: (%.3f, %.3f)-(%.3f, %.3f)'
                                 % (x1, y1, x2, y2))
            lines.append(((x1, y1), (x2, y2)))
        elif d.GetShape() == pcbnew.SHAPE_T_ARC:
            arcs.append(((T(d.GetCenter().x), T(d.GetCenter().y)), T(d.GetRadius())))
        else:
            raise ShapeError('Edge.Cuts: shape %s is not handled' % d.GetShapeStr())
    if len(lines) != 4:
        raise ShapeError('Edge.Cuts: expected the four sides of a rectangle, found %d lines' % len(lines))
    xs = [p[0] for seg in lines for p in seg]
    ys = [p[1] for seg in lines for p in seg]
    X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
    radii = sorted({round(r, 4) for _, r in arcs})
    if not arcs:
        R = 0.0
    elif len(arcs) == 4 and len(radii) == 1:
        R = radii[0]
        want = sorted((round(x, 3), round(y, 3)) for x in (X0 + R, X1 - R) for y in (Y0 + R, Y1 - R))
        if sorted((round(c[0], 3), round(c[1], 3)) for c, _ in arcs) != want:
            raise ShapeError('Edge.Cuts: the arcs are not the corners of the rectangle: %s' % arcs)
    else:
        raise ShapeError('expected four corner arcs of one radius (or none), found %d arcs with radii %s'
                         % (len(arcs), radii))
    return X0, Y0, X1 - X0, Y1 - Y0, R


def read_holes(board, prefix, X0, Y0):
    """[(x, y, drill, npth, footprint name)] of the mounting holes, relative to the board's top-left corner."""
    holes = []
    for f in board.GetFootprints():
        if f.GetReference().startswith(prefix):
            for p in f.Pads():
                if p.GetDrillSize().x > 0:
                    holes.append((T(p.GetPosition().x) - X0, T(p.GetPosition().y) - Y0, T(p.GetDrillSize().x),
                                  p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH, f.GetFPIDAsString()))
    if len(holes) != 4 or len({round(h[2], 4) for h in holes}) != 1:
        raise ShapeError('expected four mounting holes (--prefix=%s) of one diameter, found %s'
                         % (prefix, [h[:3] for h in holes]))
    if len({round(h[0], 3) for h in holes}) != 2 or len({round(h[1], 3) for h in holes}) != 2:
        raise ShapeError('the mounting holes are not on a rectangle: %s' % [h[:2] for h in holes])
    return holes


def screw_of(holes, screw):
    """The screw for the label: --screw, else the "_M<n>" of the hole footprint's name, else ''."""
    if screw:
        return screw
    m = {re.search(r'_(M\d+(?:\.\d+)?)(?![\d.])', h[4]) for h in holes}
    names = {x.group(1) for x in m if x}
    return names.pop() if len(names) == 1 else ''


def silk_path(board, X0, Y0):
    """SVG path data of the front silkscreen (texts and shapes as polygons), shifted to the top-left corner."""
    silk = pcbnew.SHAPE_POLY_SET()
    err = pcbnew.FromMM(0.005)
    items = list(board.GetDrawings())
    for f in board.GetFootprints():
        items += list(f.GraphicalItems())
        items += [fld for fld in f.GetFields() if fld.IsVisible()]
    for it in items:
        if it.GetLayer() != pcbnew.F_SilkS:
            continue
        if isinstance(it, (pcbnew.PCB_TEXT, pcbnew.PCB_FIELD)):
            it.TransformTextToPolySet(silk, 0, err, pcbnew.ERROR_INSIDE)
        else:
            it.TransformShapeToPolygon(silk, pcbnew.F_SilkS, 0, err, pcbnew.ERROR_INSIDE)
    silk.Simplify()
    out = []
    for i in range(silk.OutlineCount()):
        for chain in [silk.Outline(i)] + [silk.Hole(i, j) for j in range(silk.HoleCount(i))]:
            pts = [chain.CPoint(k) for k in range(chain.PointCount())]
            out.append('M' + ' L'.join('%.3f,%.3f' % (T(p.x) - X0, T(p.y) - Y0) for p in pts) + ' Z')
    return ' '.join(out)


def make_svg(W, H, R, holes, screw, silk):
    """The drawing as an SVG document in mm, origin at the board's top-left corner."""
    hx = sorted({round(h[0], 4) for h in holes})
    hy = sorted({round(h[1], 4) for h in holes})
    D = holes[0][2]
    npth = all(h[3] for h in holes)
    LW, THIN, TXT, ARROW = 0.16, 0.10, 1.5, 1.1    # outline and dimension line widths, text height, arrow [mm]
    G1, G2 = 4.5, 9.5                                # distance of the first and second dimension rows
    VB = (-G2 - 4.0, -G2 - 3.0, W + G2 + 26.0, H + G2 + 13.0)   # left, top, width, height
    svg = []

    def line(x1, y1, x2, y2, w=THIN, dash=None):
        style = ' stroke-dasharray="%s"' % dash if dash else ''
        svg.append('<line x1="%.3f" y1="%.3f" x2="%.3f" y2="%.3f" stroke="black" stroke-width="%.3f"%s/>'
                   % (x1, y1, x2, y2, w, style))

    def arrow(x, y, ux, uy):
        """A filled arrowhead with its tip at (x, y) pointing along (ux, uy)."""
        bx, by = x - ux * ARROW, y - uy * ARROW
        px, py = -uy * ARROW * 0.3, ux * ARROW * 0.3
        svg.append('<polygon points="%.3f,%.3f %.3f,%.3f %.3f,%.3f" fill="black"/>'
                   % (x, y, bx + px, by + py, bx - px, by - py))

    def text(x, y, s, size=TXT, anchor='middle', rot=0):
        tr = ' transform="rotate(%d %.3f %.3f)"' % (rot, x, y) if rot else ''
        svg.append('<text x="%.3f" y="%.3f" font-family="%s" font-size="%.3f" text-anchor="%s"%s>%s</text>'
                   % (x, y, FONT, size, anchor, tr, s))

    def hdim(xa, xb, y, label):
        """Horizontal dimension from xa to xb on the row y, arrows inside, label above the line."""
        line(xa, y, xb, y)
        arrow(xa, y, -1, 0)
        arrow(xb, y, 1, 0)
        text((xa + xb) / 2, y - 0.6, label)

    def vdim(ya, yb, x, label):
        """Vertical dimension from ya to yb on the column x, label left of the line, read from the right."""
        line(x, ya, x, yb)
        arrow(x, ya, 0, -1)
        arrow(x, yb, 0, 1)
        text(x - 0.6, (ya + yb) / 2, label, rot=-90)

    def leader(sx, sy, ex, ey):
        """A leader from (ex, ey) to the arrow tip (sx, sy), with an 8 mm shelf to the right for the label."""
        line(sx, sy, ex, ey)
        arrow(sx, sy, (sx - ex) / math.hypot(sx - ex, sy - ey), (sy - ey) / math.hypot(sx - ex, sy - ey))
        line(ex, ey, ex + 8.0, ey)

    svg.append('<path d="%s" fill="#b8b8b8" fill-rule="evenodd"/>' % silk)
    if R > 0:   # outline: four lines and four corner arcs as one path, clockwise from the top edge
        svg.append('<path d="M%.3f,0 L%.3f,0 A%.3f,%.3f 0 0 1 %.3f,%.3f L%.3f,%.3f A%.3f,%.3f 0 0 1 %.3f,%.3f '
                   'L%.3f,%.3f A%.3f,%.3f 0 0 1 0,%.3f L0,%.3f A%.3f,%.3f 0 0 1 %.3f,0 Z" fill="none" stroke="black" '
                   'stroke-width="%.3f"/>' % (R, W - R, R, R, W, R, W, H - R, R, R, W - R, H, R, H, R, R, H - R, R, R,
                                              R, R, LW))
    else:
        svg.append('<rect x="0" y="0" width="%.3f" height="%.3f" fill="none" stroke="black" stroke-width="%.3f"/>'
                   % (W, H, LW))
    for x, y, d, _, _ in holes:
        svg.append('<circle cx="%.3f" cy="%.3f" r="%.3f" fill="none" stroke="black" stroke-width="%.3f"/>'
                   % (x, y, d / 2, LW))
        line(x - d / 2 - 0.8, y, x + d / 2 + 0.8, y, THIN, '1.2,0.4,0.2,0.4')   # centre lines
        line(x, y - d / 2 - 0.8, x, y + d / 2 + 0.8, THIN, '1.2,0.4,0.2,0.4')

    # extension lines: board edges and hole centres up to the top rows and left to the left rows
    for x in (0, W):
        line(x, -0.8, x, -G2 - 1.0)
    for x in hx:
        line(x, min(hy) - D / 2 - 0.8, x, -G1 - 1.0, THIN, '1.2,0.4,0.2,0.4')
    for y in (0, H):
        line(-0.8, y, -G2 - 1.0, y)
    for y in hy:
        line(min(hx) - D / 2 - 0.8, y, -G1 - 1.0, y, THIN, '1.2,0.4,0.2,0.4')

    hdim(0, hx[0], -G1, fmt(hx[0]))
    hdim(hx[1], W, -G1, fmt(W - hx[1]))
    hdim(0, W, -G2, fmt(W))
    vdim(0, hy[0], -G1, fmt(hy[0]))
    vdim(hy[1], H, -G1, fmt(H - hy[1]))
    vdim(0, H, -G2, fmt(H))

    # leaders: hole diameter from the lower right hole, corner radius from the upper right corner
    x, y = hx[1], hy[1]
    ex, ey = W + 4.0, H + 3.0
    leader(x + D / 2 * math.cos(math.radians(45)), y + D / 2 * math.sin(math.radians(45)), ex, ey)
    text(ex + 0.3, ey - 0.6, '4 × φ%s' % fmt(D), anchor='start')
    plating = 'めっきなし' if npth else 'めっきあり'
    text(ex + 0.3, ey + 2.0, '%s，%s のねじ用' % (plating, screw) if screw else plating, size=1.3, anchor='start')
    if R > 0:
        cx, cy = W - R, R
        ex, ey = W + 4.0, -3.0
        leader(cx + R * math.cos(math.radians(-45)), cy + R * math.sin(math.radians(-45)), ex, ey)
        text(ex + 0.3, ey - 0.6, '4 × R%s' % fmt(R), anchor='start')

    text(VB[0] + 1.0, VB[1] + VB[3] - 1.2, '単位：mm．表（部品の面）から見た図．灰色は表のシルク．', size=1.3,
         anchor='start')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%.3f %.3f %.3f %.3f" width="%.3fmm" height="%.3fmm">\n'
            '<rect x="%.3f" y="%.3f" width="%.3f" height="%.3f" fill="white"/>\n%s\n</svg>\n'
            % (VB + (VB[2], VB[3]) + VB + ('\n'.join(svg),)))


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    opt = dict((a[2:].split('=', 1) + [''])[:2] for a in argv if a.startswith('--'))
    if len(args) != 1 or not opt.get('out'):
        sys.exit(__doc__)
    rsvg = os.environ.get('RSVG_CONVERT') or shutil.which('rsvg-convert') or '/opt/homebrew/bin/rsvg-convert'
    board = pcbnew.LoadBoard(args[0])
    try:
        X0, Y0, W, H, R = read_outline(board)
        holes = read_holes(board, opt.get('prefix', 'H'), X0, Y0)
    except ShapeError as e:
        print('render_dimensions: %s' % e)
        return 1
    screw = screw_of(holes, opt.get('screw', ''))
    doc = make_svg(W, H, R, holes, screw, silk_path(board, X0, Y0))
    src = opt.get('svg') or os.path.join(tempfile.mkdtemp(), 'dimensions.svg')
    with open(src, 'w', encoding='utf-8') as fh:
        fh.write(doc)
    out = opt['out']
    if os.path.dirname(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run([rsvg, '-w', opt.get('width', '2000'), '-b', 'white', src, '-o', out], check=True)
    hx = sorted({round(h[0], 4) for h in holes})
    hy = sorted({round(h[1], 4) for h in holes})
    print('outline %s x %s mm, corner R%s, holes %d x %s mm %s%s at x %s, y %s from the top-left corner'
          % (fmt(W), fmt(H), fmt(R), len(holes), fmt(holes[0][2]), 'NPTH' if all(h[3] for h in holes) else 'PTH',
             ' (%s)' % screw if screw else '', [fmt(v) for v in hx], [fmt(v) for v in hy]))
    print('wrote', out, '(SVG: %s)' % src)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
