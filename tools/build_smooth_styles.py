#!/usr/bin/env python3
"""Build the Bold, Italic and Bold Italic styles of Open Mincho Mono.

Bitmaps, metrics and style settings come from the matching Open Mincho Mono
Crisp style. The smooth outlines come from "Open Mincho Mono.ttf", so run
build_smooth.py and build_styles.py first. No MS Mincho data is read or used.

Bold:   vertical strokes are widened, horizontal ones only a little. Dense
        letters get less, so that their inner gaps stay open.
Italic: outlines are slanted by the same angle as the pixel sizes.

Needs: fonttools skia-pathops ttfautohint-py pillow
Usage: python3 tools/build_smooth_styles.py   (in the build folder, see build_all.py)
"""
import io
import unicodedata

from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont, newTable
from pathops import Path
from ttfautohint import StemWidthMode, ttfautohint

from build_smooth import CAP, CELL, VERSION, XH, bounds, moved, to_glyph, widen
from build_styles import SLANT, STYLES
from kana import add_kana, load_without_kana, save_both

FAMILY = "Open Mincho Mono"
HEAVIER = 92           # units added to vertical strokes (2048 per em)
HEAVIER_FLAT = 22      # units added to horizontal strokes
HEAVIER_BAR = 60       # the same for signs made only of horizontal strokes
MIN_GAP = 84           # typical white to keep between strokes
TIGHT = dict.fromkeys("%*\u2122\u00ae\u00a9@\u00a8\"\u201c\u201d\u201e\u00df\u00b6y\u00fd\u00ff", 40)  # small parts
CROWDED = "\u0142\u0436\u0491"
BARS = "-=+_\u00ac\u00ad\u00af\u00b1\u2013\u2014\u2212\u00f7"


def transformed(path, matrix):
    out = Path()
    path.draw(TransformPen(out.getPen(glyphSet=None), matrix))
    out.simplify(fix_winding=True, clockwise=True)
    return out


def fit(path, axis, lo, hi):
    """Scale the shape along one axis so that it spans lo..hi."""
    b = bounds(path)
    s = (hi - lo) / (b[axis + 2] - b[axis])
    d = lo - b[axis] * s
    return moved(path, sx=s, dx=d) if axis == 0 else moved(path, sy=s, dy=d)


def outline(path):
    """Flatten to closed polygons, for measuring only."""
    polys = []
    for cmd, a in path.segments:
        if cmd == "moveTo":
            polys.append([a[0]])
        elif cmd == "lineTo":
            polys[-1].append(a[0])
        elif cmd == "qCurveTo":
            pts, p0 = list(a), polys[-1][-1]
            while pts:
                c = pts.pop(0)
                if len(pts) == 1:
                    e = pts.pop()
                else:
                    e = ((c[0] + pts[0][0]) / 2, (c[1] + pts[0][1]) / 2)
                for i in range(1, 7):
                    t = i / 6
                    polys[-1].append(tuple((1 - t) ** 2 * p0[k] + 2 * t * (1 - t) * c[k]
                                           + t * t * e[k] for k in (0, 1)))
                p0 = e
    return polys


def gaps(path):
    """White gaps between strokes, by scanline height."""
    polys, out = outline(path), {}
    b = bounds(path)
    for y in range(int(b[1]) + 7, int(b[3]), 24):
        xs = []
        for pts in polys:
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y) != (y1 <= y):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        out[y] = [q - p for p, q in zip(xs[1::2], xs[2::2])]
    return out


def embolden(path, char):
    b = bounds(path)
    bar = char in BARS
    turned = transformed(path, (0, 1, -1, 0, 0, 0))
    heavier = widen(turned, HEAVIER_BAR if bar else HEAVIER_FLAT)
    path = transformed(heavier, (0, -1, 1, 0, 0, 0))
    if not bar:
        path = fit(path, 1, b[1], b[3])
    if bar and char not in "+\u00b1\u00f7\u00ac":
        return path

    top = 9999
    if unicodedata.decomposition(char)[:1].isdigit():
        top = CAP if char.isupper() else XH
    narrowest = TIGHT.get(char, MIN_GAP)
    if char in CROWDED:                         # as heavy as other letters all the same
        narrowest = -1
    elif unicodedata.normalize("NFD", char)[0] in "y\u0443":
        narrowest = 40
    pieces = len(list(path.contours))
    before = gaps(path)
    for extra in range(HEAVIER, 0, -4):
        wide = widen(path, extra)
        if len(list(wide.contours)) != pieces and "\u0323" not in unicodedata.normalize("NFD", char):
            continue
        # Grow outwards by a third; the rest goes into the letter.
        width = min(b[2] - b[0] + extra / 3, max(CELL - 24, b[2] - b[0]))
        mid = (b[0] + b[2]) / 2
        lo = min(max(mid - width / 2, min(12, b[0])), max(CELL - 12, b[2]) - width)
        wide = fit(wide, 0, lo, lo + width)
        # Strokes always meet somewhere, so look at the tighter third of the heights.
        # Accents are left out, so that a letter keeps its weight with any accent.
        tight = sorted(min(g) if g else 0 for y, g in gaps(wide).items()
                       if before.get(y) and y < top)
        if not tight or tight[len(tight) // 3] >= narrowest:
            return wide
    print(f"not widened: {char}")
    return path


def build(style):
    is_bold, is_italic = STYLES[style]
    f = load_without_kana(f"{FAMILY} Crisp {style}.ttf")
    regular = load_without_kana(FAMILY + ".ttf")
    source, cmap = regular.getGlyphSet(), regular.getBestCmap()
    chars = {n: chr(u) for u, n in cmap.items()}
    glyf, hmtx = f["glyf"], f["hmtx"]
    for name in f.getGlyphOrder():
        path = Path()
        source[name].draw(path.getPen(glyphSet=source))
        if len(list(path.contours)):
            path.simplify(fix_winding=True, clockwise=True)
            if is_bold:
                path = embolden(path, chars.get(name, " "))
            if is_italic:
                path = transformed(path, (1, 0, 1 / SLANT, 1, -XH / 2 / SLANT, 0))
        glyf[name] = to_glyph(path)
        glyf[name].recalcBounds(glyf)
        hmtx[name] = (CELL, glyf[name].xMin if glyf[name].numberOfContours else 0)

    # Hint without the bitmaps, then bring the hinted outlines back.
    f["OS/2"].sxHeight, f["OS/2"].sCapHeight = XH, CAP
    buf = io.BytesIO()
    f.save(buf)
    bare = TTFont(io.BytesIO(buf.getvalue()))
    for t in ("EBDT", "EBLC", "gasp"):
        del bare[t]
    buf = io.BytesIO()
    bare.save(buf)
    strong = StemWidthMode.STRONG
    hinted = TTFont(io.BytesIO(ttfautohint(
        in_buffer=buf.getvalue(), hinting_range_min=8, hinting_range_max=72,
        hinting_limit=200, gray_stem_width_mode=strong, gdi_cleartype_stem_width_mode=strong,
        dw_cleartype_stem_width_mode=strong, no_info=True)))
    order = f.getGlyphOrder()
    new = newTable("glyf")
    new.glyphs, new.glyphOrder = {}, order
    for a, b in zip(order, hinted.getGlyphOrder(), strict=True):
        new.glyphs[a] = hinted["glyf"][b]
    f["glyf"] = new
    for t in ("fpgm", "prep", "cvt ", "maxp"):
        if t in hinted:
            f[t] = hinted[t]

    f["gasp"] = regular["gasp"]
    f["head"].flags = regular["head"].flags
    f["head"].fontRevision = regular["head"].fontRevision
    for k in ("underlinePosition", "underlineThickness"):
        setattr(f["post"], k, getattr(regular["post"], k))
    how = " and ".join(["vertical strokes widened, horizontal strokes slightly thickened"] * is_bold
                       + ["slanted by one unit in every four"] * is_italic)
    ps = "OpenMinchoMono-" + style.replace(" ", "")
    text = {1: FAMILY, 3: f"{ps}-{VERSION}-2026", 4: f"{FAMILY} {style}",
            5: "Version " + VERSION, 6: ps,
            10: regular["name"].getDebugName(10) + f" {style} style made 2026-12-31 from the regular "
                f"Open Mincho Mono {VERSION} (outlines: {how}) and Open Mincho Mono Pixel {style} "
                "(bitmaps, unchanged)."}
    for n in f["name"].names:
        if n.nameID in text:
            n.string = text[n.nameID]
    add_kana(f)                                 # upright, regular weight
    return f


def main():
    for style in STYLES:
        out = f"{FAMILY} {style}"
        save_both(build(style), out + ".ttf")
        print("built", out)


if __name__ == "__main__":
    main()
