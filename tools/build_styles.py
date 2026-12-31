#!/usr/bin/env python3
"""Build the Bold, Italic and Bold Italic styles of Open Mincho Mono Crisp.

Everything is derived from "Open Mincho Mono Crisp.ttf" in the repository root; no
other font is read, except for the kana that kana.py adds to all four styles so
that Windows uses the pixel sizes. Kana stay upright and in regular weight.
The regular font is rewritten too, with its other characters unchanged:

    pip install fonttools pillow
    python3 tools/build_styles.py

Bold:   vertical strokes grow from one to two pixels, inwards where they would
        otherwise touch the next letter. Horizontal strokes stay one pixel.
        A pixel is never added where it would close a counter or join strokes.
Italic: rows are slanted by one pixel in every four. The steps are placed per size
        so that they stay away from the round tops and bottoms of small letters.
"""
import copy
import math
import os
import sys

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from build_letters import BASE
from kana import KANA, add_kana, load_without_kana, save_both
from pairs import MIRROR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAMILY = "Open Mincho Mono Crisp"
VERSION = "3.000"
OUTLINE_PPEM = 16          # the outlines trace this bitmap size
SLANT = 4                  # rows per pixel of slant
THICKEN_DOWN = "-=+\u2013\u2014\u2212\u00f7\u00ac\u00b1\u00ad"
STYLES = {"Bold": (True, False), "Italic": (False, True), "Bold Italic": (True, True)}


# --- bitmaps ---------------------------------------------------------------

def unpack(data, w, h):
    bits = "".join(f"{b:08b}" for b in data)
    return [[int(v) for v in bits[y * w:(y + 1) * w]] for y in range(h)]


def pack(grid):
    bits = "".join(str(v) for row in grid for v in row)
    bits += "0" * (-len(bits) % 8)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))


def runs(row):
    out, c = [], 0
    while c < len(row):
        if row[c]:
            a = c
            while c < len(row) and row[c]:
                c += 1
            out.append((a, c - 1))
        else:
            c += 1
    return out


def components(g):
    h, w, seen, out = len(g), len(g[0]), set(), []
    for r in range(h):
        for c in range(w):
            if g[r][c] and (r, c) not in seen:
                stack, comp = [(r, c)], []
                seen.add((r, c))
                while stack:
                    y, x = stack.pop()
                    comp.append((y, x))
                    for q in [(y + a, x + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]:
                        if (0 <= q[0] < h and 0 <= q[1] < w and g[q[0]][q[1]]
                                and q not in seen):
                            seen.add(q)
                            stack.append(q)
                out.append(comp)
    return out


def keeps_shape(g, r, c):
    """True if inking (r, c) neither joins strokes nor closes a counter."""
    h, w = len(g), len(g[0])
    ring = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]
    n = [0 <= r + a < h and 0 <= c + b < w and g[r + a][c + b] for a, b in ring]
    gaps = sum(1 for i in (1, 3, 5, 7)
               if not n[i] and (n[(i + 1) % 8] or n[(i + 2) % 8]))
    return gaps == 1


def embolden(src, char):
    g = [row[:] for row in src]
    h, w = len(g), len(g[0])
    comps = components(src)
    if not comps:
        return g
    limit = max(w - 2, max(c for k in comps for _, c in k))  # keep a gap to the next cell

    def free(r, t, d):
        if not 0 <= t <= limit:
            return False
        return bool(g[r][t]) or not (0 <= t + d < w and g[r][t + d])

    owner = {p: i for i, k in enumerate(comps) for p in k}
    lone = []  # components with a single run in every row, such as l or /
    for k in comps:
        rows = {}
        for r, c in k:
            rows.setdefault(r, []).append(c)
        lone.append(all(max(v) - min(v) + 1 == len(v) for v in rows.values()))
    one = {(r, a) for r in range(h) for a, b in runs(src[r]) if a == b}
    for r, c in sorted(one, key=lambda p: (p[1], p[0])):
        if (r - 1, c) in one:
            continue
        stem = []
        while (r, c) in one:
            stem.append(r)
            r += 1
        i = owner[(stem[0], c)]
        cols = [q[1] for q in comps[i]]
        d = 1
        if lone[i]:
            if max(cols) + 1 > limit and min(cols) > 0:
                d = -1
        elif (c > (min(cols) + max(cols)) / 2
              and any(b < c for r2 in stem for _, b in runs(src[r2]))):
            d = -1
        ok = {s: [r2 for r2 in stem if free(r2, c + s, s)] for s in (1, -1)}
        if len(ok[-d]) > len(ok[d]) and not lone[i]:
            d = -d
        for r2 in ok[d]:
            if keeps_shape(g, r2, c + d):
                g[r2][c + d] = 1

    # Matching dots (diaeresis, ellipsis) grow together or not at all.
    small = [k for k in comps if len(k) <= 2]
    for k in small:
        group = [m for m in small if {r for r, _ in m} == {r for r, _ in k}]
        if len(group) > 1:
            grown = [[(r, c + s) for r, c in m for s in (1, -1)
                      if 0 <= c + s < w and g[r][c + s] and not src[r][c + s]]
                     for m in group]
            if len({len(x) for x in grown}) > 1:
                for r, c in (p for x in grown for p in x):
                    g[r][c] = 0

    if char in "[]":  # keep the arms longer than the thickened stem
        for r in range(h):
            for a, b in runs(src[r]):
                if b > a:
                    t = b + 1 if char == "[" else a - 1
                    if 0 <= t <= limit:
                        g[r][t] = 1

    if char in THICKEN_DOWN:
        for r in range(h - 2, -1, -1):
            for a, b in runs(src[r]):
                if b > a and not (r + 2 < h and any(src[r + 2][a:b + 1])):
                    g[r + 1][a:b + 1] = [1] * (b - a + 1)
    return g


def keep_distinct(regular, bold, added):
    """Undo growth in the rows that tell two characters apart, if they now match.

    Characters added in version 3 give way to the older ones, which stay as they were.
    """
    names = sorted(bold, key=lambda n: n in added)
    for i, b in enumerate(names):
        for a in names[:i]:
            if b in added and regular[a] == regular[b]:
                bold[b] = [row[:] for row in bold[a]]
                break
        for a in names[:i]:
            if bold[a] == bold[b] and regular[a] != regular[b]:
                for y, (p, q) in enumerate(zip(regular[a], regular[b])):
                    if p != q:
                        bold[b][y] = q[:]
                        if a in added or b not in added:
                            bold[a][y] = p[:]
    return bold


def columns(g):
    """First and last inked column."""
    cols = [x for row in g for x, v in enumerate(row) if v]
    return min(cols), max(cols)


def mirrored(g, middle):
    """Flip left to right: column x becomes middle - x."""
    assert columns(g)[1] <= middle, "ink outside the cell"
    return [[row[middle - x] if 0 <= middle - x < len(row) else 0 for x in range(len(row))]
            for row in g]


def slant_steps(x_height, cap_height):
    """Return row_shift(height above baseline) for one bitmap size."""
    def distance(first):
        steps = [b for b in range(first - SLANT, cap_height, SLANT)]
        near = lambda top: min([min(b, top - b) for b in steps if 0 < b < top] or [top])
        return near(x_height), near(cap_height), first
    first = max(range(1, SLANT + 1), key=distance)
    zero = ((x_height - 1) // 2 - first) // SLANT
    return lambda height: (height - first) // SLANT - zero


def slant(g, shift, left, right):
    """Shift row y by shift[y]; the grid gains `left` and `right` columns."""
    h, w = len(g), len(g[0])
    out = [[0] * (w + left + right) for _ in range(h)]
    tall = set()
    for comp in components(g):
        rows = sorted({y for y, _ in comp})
        if len(rows) > 3:
            tall.update(comp)
        for y, x in comp:
            # Dots and accents move as one piece, so no step cuts through them.
            row = rows[len(rows) // 2] if len(rows) <= 3 else y
            out[y][x + left + shift[row]] = 1
    # Where a rising diagonal crosses a step, bridge the one-pixel break.
    for y in range(h - 1):
        if shift[y] == shift[y + 1]:
            continue
        for x in range(1, w):
            if (y, x) in tall and g[y][x] and g[y + 1][x - 1] and not g[y][x - 1] and not g[y + 1][x]:
                out[y][x + left + shift[y] - 1] = 1
    return out


# --- outlines --------------------------------------------------------------

def trace(grid, ascent, left, unit):
    """Trace pixels to outlines, clockwise, keeping diagonal pixels separate."""
    h, w = len(grid), len(grid[0])
    ink = lambda x, y: 0 <= x < w and 0 <= y < h and grid[y][x]
    edges = {}
    for y in range(h):
        for x in range(w):
            if not grid[y][x]:
                continue
            for a, b, nx, ny in (((x, y), (x + 1, y), x, y - 1),
                                 ((x + 1, y), (x + 1, y + 1), x + 1, y),
                                 ((x + 1, y + 1), (x, y + 1), x, y + 1),
                                 ((x, y + 1), (x, y), x - 1, y)):
                if not ink(nx, ny):
                    edges.setdefault(a, []).append(b)
    pen = TTGlyphPen(None)
    while edges:
        start = min(edges)
        points, p, heading = [], start, None
        while True:
            options = edges[p]
            if heading and len(options) > 1:  # turn right, staying on this pixel
                q = next(o for o in options
                         if (o[0] - p[0], o[1] - p[1]) == (-heading[1], heading[0]))
            else:
                q = options[0]
            options.remove(q)
            if not options:
                del edges[p]
            new = (q[0] - p[0], q[1] - p[1])
            if new != heading:
                points.append(p)
            heading, p = new, q
            if p == start:
                break
        pts = [((x - left) * unit, (ascent - y) * unit) for x, y in points]
        pen.moveTo(pts[0])
        for q in pts[1:]:
            pen.lineTo(q)
        pen.closePath()
    return pen.glyph()


# --- font ------------------------------------------------------------------

def build(style):
    is_bold, is_italic = STYLES[style]
    font = load_without_kana(os.path.join(ROOT, FAMILY + ".ttf"))
    cmap = font.getBestCmap()
    chars = {name: chr(code) for code, name in cmap.items()}
    older = set(TTFont(BASE).getBestCmap())

    for strike, data in zip(font["EBLC"].strikes, font["EBDT"].strikeData):
        table = strike.indexSubTables[0]
        m = table.metrics
        w, h, ascent = m.width, m.height, m.horiBearingY
        grids = {n: unpack(data[n].imageData, w, h) for n in table.names}
        if is_bold:
            regular = grids
            grids = keep_distinct(grids, {n: embolden(g, chars.get(n, ""))
                                          for n, g in grids.items()},
                                  {n for n, c in chars.items() if ord(c) not in older})
            for pair in MIRROR:                 # closing = opening, mirrored
                a, b = (cmap[ord(c)] for c in pair)
                grids[b] = mirrored(grids[a], columns(regular[a])[0] + columns(regular[b])[1])
        left = right = 0
        if is_italic:
            top = lambda c: ascent - min(y for y, row in enumerate(grids[cmap[ord(c)]]) if any(row))
            step = slant_steps(top("x"), top("H"))
            shift = [step(ascent - 1 - y) for y in range(h)]
            for g in grids.values():
                for y, row in enumerate(g):
                    for a, b in runs(row):
                        left = max(left, -(a + shift[y]))
                        right = max(right, b + shift[y] - (w - 1))
            left, right = left + 1, right + 1  # room for marks that move as one piece
            grids = {n: slant(g, shift, left, right) for n, g in grids.items()}
            while not any(row[0] for g in grids.values() for row in g):
                grids, left = {n: [row[1:] for row in g] for n, g in grids.items()}, left - 1
            while not any(row[-1] for g in grids.values() for row in g):
                grids, right = {n: [row[:-1] for row in g] for n, g in grids.items()}, right - 1
        m.width, m.horiBearingX = w + left + right, -left
        m.vertBearingX -= left
        for n in table.names:
            data[n].imageData = pack(grids[n])
        table.imageSize = len(pack(grids[table.names[0]]))
        line = strike.bitmapSizeTable.hori
        line.widthMax, line.minOriginSB, line.minAdvanceSB = m.width, -left, -right
        if is_italic:
            line.caretSlopeNumerator, line.caretSlopeDenominator = SLANT, 1
        if strike.bitmapSizeTable.ppemY == OUTLINE_PPEM:
            unit = font["head"].unitsPerEm // OUTLINE_PPEM
            for n, g in grids.items():
                font["glyf"][n] = trace(g, ascent, left, unit)

    glyf, hmtx = font["glyf"], font["hmtx"]
    for n in font.getGlyphOrder():
        glyf[n].recalcBounds(glyf)
        hmtx[n] = (hmtx[n][0], getattr(glyf[n], "xMin", 0) if glyf[n].numberOfContours else 0)

    angle = -math.degrees(math.atan(1 / SLANT)) if is_italic else 0
    font["head"].macStyle = is_bold | is_italic << 1
    font["OS/2"].fsSelection = is_italic | is_bold << 5
    font["OS/2"].usWeightClass = 700 if is_bold else 400
    font["post"].italicAngle = round(angle, 2)
    if is_italic:
        font["hhea"].caretSlopeRise, font["hhea"].caretSlopeRun = SLANT, 1

    how = {"Bold": "vertical strokes thickened to two pixels",
           "Italic": "slanted by one pixel in every four rows",
           "Bold Italic": "vertical strokes thickened to two pixels, then slanted by "
                          "one pixel in every four rows"}[style]
    ps = "OpenMinchoMonoCrisp-" + style.replace(" ", "")
    names = font["name"]
    version = VERSION
    for rec in list(names.names):
        text = {1: FAMILY, 2: style, 3: f"{ps}-{version}-2026", 4: f"{FAMILY} {style}", 6: ps}.get(rec.nameID)
        if rec.nameID == 10:
            text = (str(rec) + f" {style} style made 2026-12-31 from the regular "
                    f"{FAMILY} {version}: {how}.")
        if text:
            names.setName(text, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
    return font


def finish(font):
    """Set the version and add kana, with pixel outlines like the other characters."""
    names = font["name"]
    old = names.getDebugName(5).split()[-1]
    for rec in names.names:
        if rec.nameID in (3, 5):
            rec.string = rec.toUnicode().replace(old, VERSION)
    font["head"].fontRevision = float(VERSION)
    add_kana(font)
    cmap = font.getBestCmap()
    for strike, data in zip(font["EBLC"].strikes, font["EBDT"].strikeData):
        if strike.bitmapSizeTable.ppemY != OUTLINE_PPEM:
            continue
        m = strike.indexSubTables[-1].metrics
        for u in KANA:
            n = cmap[u]
            grid = unpack(data[n].imageData, m.width, m.height)
            g = font["glyf"][n] = trace(grid, m.horiBearingY, 0, font["head"].unitsPerEm // OUTLINE_PPEM)
            g.recalcBounds(font["glyf"])
            font["hmtx"][n] = (font["hmtx"][n][0], g.xMin if g.numberOfContours else 0)
    return font


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else ROOT
    fonts = {"": load_without_kana(os.path.join(ROOT, FAMILY + ".ttf"))}
    fonts.update((" " + style, build(style)) for style in STYLES)
    for style, font in fonts.items():
        save_both(finish(font), os.path.join(out, FAMILY + style + ".ttf"))
        print("built", FAMILY + style)


if __name__ == "__main__":
    main()
