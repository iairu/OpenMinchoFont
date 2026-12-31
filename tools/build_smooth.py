#!/usr/bin/env python3
"""Build Open Mincho Mono: pixel bitmaps up to 22 px, smooth outlines above.

Bitmaps, metrics and character set come from "Open Mincho Mono Crisp.ttf".
Outlines come from AR PL UMing (Arphic Public License), modified here.
No MS Mincho data is read or used.

Needs: fonttools skia-pathops ttfautohint-py pillow
Usage: python3 tools/build_smooth.py   (in the build folder, see build_all.py)
"""
import io
import math
import unicodedata
from fontTools.misc.bezierTools import splitQuadraticAtT
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from pathops import Path, PathPen, op, PathOp
from ttfautohint import StemWidthMode, ttfautohint

from kana import add_kana, load_without_kana, save_both
from pairs import MIRROR
from strokes_world import LETTERS, SAME

PIXEL = "Open Mincho Mono Crisp.ttf"
UMING = "derivedFrom/uming/uming.ttc"
HANAZONO = "derivedFrom/hanazono/HanaMinA.ttf"  # Cyrillic
OUT = "Open Mincho Mono"
VERSION = "3.000"

CELL = 1024            # advance width, 2048 units per em
BASE = 76              # UMing draws its Latin this far above the baseline (1024 em)
SX, SY = 2.0, 2.2      # 1024 -> 2048 em; 10% taller, to follow the 20-22 px bitmaps
BOLDER = 20            # widen vertical strokes only: thin horizontals stay thin
CAP, XH = 1360, 924    # resulting cap height and x-height

um = TTFont(UMING, fontNumber=0)
ugs, ucm = um.getGlyphSet(), um.getBestCmap()


# ---------- path helpers ----------
def rec_to_path(draw):
    p = Path()
    draw(p.getPen(glyphSet=None))
    return p


def moved(path, dx=0, dy=0, sx=1, sy=1, rot180=False):
    out = Path()
    t = (sx, 0, 0, sy, dx, dy) if not rot180 else (-1, 0, 0, -1, dx, dy)
    path.draw(TransformPen(out.getPen(glyphSet=None), t))
    out.simplify(fix_winding=True, clockwise=True)
    return out


def union(*paths):
    r = Path()
    for p in paths:
        r = op(r, p, PathOp.UNION, fix_winding=True)
    r.simplify(fix_winding=True, clockwise=True)
    return r


def poly(*pts):
    def draw(pen):
        pen.moveTo(pts[0])
        for q in pts[1:]:
            pen.lineTo(q)
        pen.closePath()
    p = rec_to_path(draw)
    p.simplify(fix_winding=True, clockwise=True)
    return p


def rect(x0, y0, x1, y1):
    return poly((x0, y0), (x0, y1), (x1, y1), (x1, y0))


def bar(x0, y0, x1, y1, w):
    """Slanted stroke, w wide, with flat horizontal ends."""
    dx, dy = x1 - x0, y1 - y0
    h = w * math.hypot(dx, dy) / abs(dy) / 2
    return poly((x0 - h, y0), (x1 - h, y1), (x1 + h, y1), (x0 + h, y0))


def bounds(p):
    return p.bounds


def widen(path, d):
    """Grow (d>0) or shrink (d<0) the shape horizontally by d in total.

    Every y-monotone piece moves sideways as a whole, so curves keep their
    shape and horizontal strokes keep their thickness.
    """
    rec = RecordingPen()
    path.draw(rec)
    contours, segs, start, cur = [], [], None, None
    for cmd, a in rec.value:
        if cmd == "moveTo":
            segs, start, cur = [], a[0], a[0]
        elif cmd == "lineTo":
            segs.append((cur, a[0])); cur = a[0]
        elif cmd == "qCurveTo":
            if a[-1] is None:                   # contour without on-curve points
                start = cur = ((a[-2][0] + a[0][0]) / 2, (a[-2][1] + a[0][1]) / 2)
                segs, a = [], a[:-1] + (cur,)
            for c, e in decomposeQuadraticSegment(a):
                den = cur[1] - 2 * c[1] + e[1]
                t = (cur[1] - c[1]) / den if den else -1
                parts = splitQuadraticAtT(cur, c, e, t) if 0.001 < t < 0.999 else [(cur, c, e)]
                segs.extend(parts); cur = e
        elif cmd in ("closePath", "endPath"):
            if cur != start:
                segs.append((cur, start))
            contours.append(segs)
        else:
            raise ValueError(cmd)
    out = Path()
    pen = out.getPen(glyphSet=None)
    for segs in contours:
        first = True
        for s in segs:
            dy = s[-1][1] - s[0][1]
            if abs(dy) < 1e-6:
                continue
            o = -d / 2 if dy > 0 else d / 2     # outer contours are clockwise
            pts = [(x + o, y) for x, y in s]
            if first:
                pen.moveTo(pts[0]); first = False
            else:
                pen.lineTo(pts[0])
            pen.lineTo(pts[1]) if len(pts) == 2 else pen.qCurveTo(*pts[1:])
        if not first:
            pen.closePath()
    out.simplify(fix_winding=True, clockwise=True)
    return out


CEDILLA = "uni0327"
CAP_MARK_TOP = 1764    # keep accents on capitals inside the line


def short_cedilla(p):
    """Fit the cedilla between the baseline and the bottom of the line."""
    b = bounds(p)
    p = moved(fit_y(p, -300, 6), sx=.9, dx=.1 * (b[0] + b[2]) / 2)
    return p


def um_path(name, d=BOLDER, dx=0, dy=0):
    """One UMing glyph (components merged), scaled to our grid and widened."""
    g = um["glyf"][name]
    if g.isComposite():
        base = g.components[-1].glyphName       # UMing lists the mark first
        parts = [um_path(base, d, dx + g.components[-1].x, dy + g.components[-1].y)]
        for c in g.components[:-1]:
            mark = um_path(c.glyphName, d, dx + c.x, dy + c.y)
            if c.glyphName == CEDILLA:
                mark = short_cedilla(mark)
            elif bounds(mark)[3] > CAP_MARK_TOP:
                mark = moved(mark, dy=CAP_MARK_TOP - bounds(mark)[3])
            elif bounds(mark)[1] < -300 and bounds(mark)[3] < 0:             # the dot below
                mark = moved(mark, dy=-300 - bounds(mark)[1])
            parts.append(mark)
        return union(*parts)
    raw = DecomposingRecordingPen(ugs)
    ugs[name].draw(raw)
    p = Path()
    raw.replay(TransformPen(p.getPen(glyphSet=None),
                            (SX, 0, 0, SY, dx * SX, (dy - BASE) * SY)))
    p.simplify(fix_winding=True, clockwise=True)
    return widen(p, d) if d else p


def U(ch, d=BOLDER):
    return um_path(ucm[ord(ch)], d)


hana = TTFont(HANAZONO)
hgs, hcm = hana.getGlyphSet(), hana.getBestCmap()
HANA_BASE, HANA_XH, HANA_CAP = 25, 473, 747     # its baseline, x-height and cap height (1024 em)


def hana_path(ch):
    """A Cyrillic letter of Hanazono Mincho, brought to the height and weight of the Latin ones."""
    sy = XH / HANA_XH if ch.islower() else CAP / HANA_CAP
    raw = DecomposingRecordingPen(hgs)
    hgs[hcm[ord(ch)]].draw(raw)
    p = Path()
    raw.replay(TransformPen(p.getPen(glyphSet=None), (SX, 0, 0, sy, 26, -HANA_BASE * sy)))
    p.simplify(fix_winding=True, clockwise=True)
    return widen(p, HANA_WEIGHT)


HANA_WEIGHT = -8


def letter(ch):
    """Letters that UMing lacks: Cyrillic, and Latin ones made from their parts."""
    ch = SAME.get(ch, ch)
    if ord(ch) in ucm and not 0x400 <= ord(ch) < 0x500:     # its Cyrillic is two cells wide
        return U(ch)
    if ch in LETTERS:
        return hana_path(ch)
    return composed(ch)


def composed(ch):
    base, *marks = unicodedata.normalize("NFD", ch)
    upper = base.isupper()
    if base in "\u0456\u0458":
        base = "\u0131"
    out = letter(base)
    for m in marks:                             # as high as on the Latin letters
        like = {"\u0306": "\u0102\u0103", "\u0308": "\u00cb\u00eb", "\u0301": "\u00c9\u00e9",
                "\u0300": "\u00c8\u00e8"}[m][not upper]
        plain = unicodedata.normalize("NFD", like)[0]
        mark = op(U(like), rect(-500, -500, 1500, (CAP if upper else XH) + 24), PathOp.DIFFERENCE,
                  fix_winding=True)
        b, c = bounds(U(plain)), bounds(out)
        out = union(out, moved(mark, dx=(c[0] + c[2] - b[0] - b[2]) / 2))
    return out


def centred(p, cx=CELL / 2):
    b = bounds(p)
    return moved(p, dx=cx - (b[0] + b[2]) / 2)


def fit_y(p, lo, hi):
    b = bounds(p)
    s = (hi - lo) / (b[3] - b[1])
    return moved(p, sy=s, dy=lo - b[1] * s)


# ---------- special characters ----------
def specials():
    S = {}
    # Thin, even slashes, brackets and signs instead of UMing's heavy ones.
    lo, hi, w = -190, 1590, 74
    S["/"] = bar(120, lo, 904, hi, w)
    S["\\"] = bar(904, lo, 120, hi, w)
    S["|"] = rect(512 - 37, -230, 512 + 37, 1660)
    S["\u00a6"] = union(rect(475, -230, 549, 600), rect(475, 830, 549, 1660))
    S["#"] = union(bar(270, 0, 400, CAP, 74), bar(624, 0, 754, CAP, 74),
                   rect(90, 440, 900, 500), rect(124, 860, 934, 920))
    for c in "[](){}":
        S[c] = fit_y(U(c, 0 if c in "()" else -26), lo, hi)
    for c in "<>":
        S[c] = U(c, -10)
    pb = bounds(U("+"))
    mid = round((pb[1] + pb[3]) / 2)            # line dashes up with the plus sign
    S["\u2212"] = rect(110, mid - 32, 914, mid + 32)
    S["-"] = rect(200, mid - 32, 824, mid + 32)
    S["\u00ad"] = S["-"]
    S["\u2013"] = rect(60, mid - 32, 964, mid + 32)
    S["\u2014"] = rect(0, mid - 32, 1024, mid + 32)
    t = U("~", 10); b = bounds(t)
    S["~"] = moved(t, dy=mid - (b[1] + b[3]) / 2)
    S["_"] = rect(0, -200, 1024, -136)

    comma, dot = centred(U(",", 10)), centred(U(".", 10))
    cb, db = bounds(comma), bounds(dot)
    up = CAP + 40 - cb[3]                       # raise a comma to quote height
    low = comma
    high = moved(comma, dy=up)
    hb = bounds(high)
    turned = moved(high, rot180=True, dx=CELL, dy=hb[1] + hb[3])
    gap = 170
    pair = lambda p: union(moved(p, dx=-gap), moved(p, dx=gap))
    S["\u201a"], S["\u201e"] = low, pair(low)
    S["\u2019"], S["\u201d"] = high, pair(high)
    S["\u2018"], S["\u201c"] = turned, pair(turned)
    small = moved(dot, sx=.8, sy=.8, dx=512 * .2, dy=0)
    sb = bounds(small)
    small = moved(small, dy=db[1] - sb[1])
    S["\u2026"] = union(*(moved(small, dx=k * 330) for k in (-1, 0, 1)))
    big = moved(dot, sx=1.9, sy=1.9, dx=-512 * .9)
    bb = bounds(big)
    S["\u2022"] = moved(big, dy=mid - (bb[1] + bb[3]) / 2)
    car = um_path("uni030C", BOLDER)
    S["\u02c7"] = moved(centred(car), dy=CAP + 60 - bounds(car)[3])

    S["\u00b8"] = short_cedilla(U("\u00b8"))

    # Single guillemets: half of the double ones.
    for one, two in (("\u2039", "\u00ab"), ("\u203a", "\u00bb")):
        parts = []
        for c in U(two).contours:
            q = Path(); c.draw(q.getPen(glyphSet=None)); parts.append(q)
        S[one] = centred(min(parts, key=lambda q: bounds(q)[0]))

    # Daggers: a tapering stem with crossbars.
    top = CAP + 40
    stem = poly((512 - 52, top), (512 + 52, top), (512 + 24, -160), (512 - 24, -160))
    cross = lambda y: union(rect(170, y - 30, 854, y + 30),
                            rect(170, y - 58, 214, y + 58), rect(810, y - 58, 854, y + 58))
    S["\u2020"] = union(stem, cross(940))
    stem2 = poly((512 - 40, top), (512 + 40, top), (512 + 40, -160), (512 - 40, -160))
    S["\u2021"] = union(stem2, cross(1000), cross(240))

    S["'"] = centred(U("'"))
    for a, b in MIRROR:                         # closing = opening, mirrored
        p = S.get(a) or U(a)
        S[b] = moved(p, sx=-1, dx=CELL)

    def letter(ch, x):
        return moved(U(ch, 60), sx=.5, sy=.5, dx=x, dy=CAP * .5)
    S["\u2122"] = union(letter("T", 0), letter("M", 512))
    return S


# ---------- assemble ----------
def to_glyph(path):
    pen = TTGlyphPen(None)
    path.draw(pen)
    g = pen.glyph()
    g.coordinates.toInt()
    return g


def main():
    f = load_without_kana(PIXEL)
    glyf, hmtx = f["glyf"], f["hmtx"]
    S = specials()
    for u, name in f.getBestCmap().items():
        ch = chr(u)
        if u in (0x20, 0xA0):
            continue
        p = S.get(ch) or letter(ch)
        b = bounds(p)
        # Keep every glyph inside its own cell and the line.
        if b[2] - b[0] > CELL:
            p = moved(p, sx=CELL / (b[2] - b[0])); b = bounds(p)
        dx = -b[0] if b[0] < 0 else min(0, CELL - b[2])
        if dx:
            p = moved(p, dx=dx)
        if bounds(p)[3] > 1792 or bounds(p)[1] < -320:
            print("outside line:", ch, bounds(p))
        glyf[name] = to_glyph(p)
        hmtx[name] = (CELL, 0)
    box = union(rect(128, 0, 896, CAP))
    hole = rect(196, 60, 828, CAP - 60)
    glyf[".notdef"] = to_glyph(op(box, hole, PathOp.DIFFERENCE, fix_winding=True))
    for n in f.getGlyphOrder():
        g = glyf[n]
        g.recalcBounds(glyf)
        hmtx[n] = (CELL, getattr(g, "xMin", 0) if g.numberOfContours else 0)

    # Hint without the bitmaps, then bring the hinted outlines back.
    h = load_without_kana(PIXEL)
    h["glyf"], h["hmtx"] = glyf, hmtx
    for t in ("EBDT", "EBLC", "gasp"):
        del h[t]
    h["OS/2"].sxHeight, h["OS/2"].sCapHeight = XH, CAP
    buf = io.BytesIO(); h.save(buf)
    hinted = TTFont(io.BytesIO(ttfautohint(
        in_buffer=buf.getvalue(), hinting_range_min=8, hinting_range_max=72,
        hinting_limit=200, gray_stem_width_mode=StemWidthMode.STRONG,
        gdi_cleartype_stem_width_mode=StemWidthMode.STRONG,
        dw_cleartype_stem_width_mode=StemWidthMode.STRONG, no_info=True)))
    assert len(hinted.getGlyphOrder()) == len(f.getGlyphOrder())
    order = f.getGlyphOrder()
    new_glyf = newTable("glyf"); new_glyf.glyphs = {}; new_glyf.glyphOrder = order
    for a, b in zip(order, hinted.getGlyphOrder()):
        new_glyf.glyphs[a] = hinted["glyf"][b]
    f["glyf"] = new_glyf
    for t in ("fpgm", "prep", "cvt ", "maxp"):
        if t in hinted:
            f[t] = hinted[t]

    # Pixel sizes: bitmaps, or plain grid-fitted smoothing in apps that ignore
    # them. Above 22 px: symmetric smoothing too.
    gasp = newTable("gasp"); gasp.version = 1
    gasp.gaspRange = {22: 0x0007, 0xFFFF: 0x000F}
    f["gasp"] = gasp

    f["OS/2"].sxHeight, f["OS/2"].sCapHeight = XH, CAP
    f["post"].underlinePosition, f["post"].underlineThickness = -150, 64
    f["head"].fontRevision = float(VERSION)
    f["head"].flags |= 0x0008                   # whole-pixel sizes
    names = {
        1: "Open Mincho Mono", 4: "Open Mincho Mono", 5: "Version " + VERSION,
        3: f"OpenMinchoMono-{VERSION}-2026", 6: "OpenMinchoMono-Regular",
        10: ("Open Mincho Mono, made 2026-12-31 from Open Mincho Mono Pixel 1.004 and AR PL UMing "
             "0.2.20080216.2. Up to 22 px it uses the Pixel font's bitmaps, unchanged. Above that it uses "
             "UMing's Latin outlines, modified 2026-12-31: made 10% taller, moved to the baseline, vertical "
             "strokes widened, hinted with ttfautohint; slashes, brackets, dashes, quotes, ellipsis, tilde, "
             "number sign, daggers, single guillemets, trademark and some other symbols redrawn, thinned or "
             "repositioned. Contains no glyph data from MS Mincho. Bitmap sources: UMing (11-14 px), uni16m "
             "(15-16 px), Ayu 18 (17-18 px), Kappa 20 and Ayu 20 (19-22 px), misc-fixed (10 px and some "
             "symbols). Sony's permission notice is in SONYPNTC.txt."),
    }
    for n in f["name"].names:
        if n.nameID in names:
            n.string = names[n.nameID]
    add_kana(f)
    save_both(f, OUT + ".ttf")
    print("built", len(order), "glyphs")


if __name__ == "__main__":
    main()
