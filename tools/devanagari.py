"""Devanagari for Hindi: letters, joined forms, and the rules that join them.

The shapes come from the ind24 and ind1c24 fonts of intlfonts (public domain, 24 px).
Their centre lines are taken, smoothed and drawn again with a pen: one pixel wide for the
pixel sizes, and as outlines for all others. Letters take one cell where they fit and two
where they do not, so Hindi keeps to the grid. No MS Mincho data.
"""
import math
import os

import numpy as np
from pathops import LineCap, LineJoin, Path, PathOp, op

from build_one_pixel import chains, curve, simpler, thin, walk
from skeletons import straight

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "derivedFrom", "intlfonts")
ROWS, ASCENT = 27, 22                           # of the source, for a cell of 12 x 24
UNIT = 1024 / 12

LETTERS = {u: 0x2133 + i for i, u in enumerate(
    [*range(0x0915, 0x0930), 0x095F, *range(0x0930, 0x093A)])}
LETTERS.update({0x0905 + i: 0x2124 + i for i in range(7)})
LETTERS.update({0x090E: 0x212B, 0x090F: 0x212C, 0x0910: 0x212D, 0x090D: 0x212E, 0x0912: 0x212F, 0x0913: 0x2130,
                0x0914: 0x2131, 0x0911: 0x2132, 0x0903: 0x2123, 0x0950: 0x2321, 0x090C: 0x2326, 0x0961: 0x2327,
                0x0960: 0x232A, 0x0958: 0x2333, 0x0959: 0x2334, 0x095A: 0x2335, 0x095B: 0x233A, 0x095C: 0x233F,
                0x095D: 0x2340, 0x095E: 0x2349, 0x093D: 0x234A, 0x0964: 0x216A})
LETTERS.update({0x0966 + i: 0x2171 + i for i in range(10)})
LETTERS[0x093E] = 0x215A
MARKS = {0x0901: 0x2121, 0x0902: 0x2122, 0x0941: 0x215D, 0x0942: 0x215E, 0x0943: 0x215F, 0x0946: 0x2160,
         0x0947: 0x2161, 0x0948: 0x2162, 0x0945: 0x2163, 0x094D: 0x2168, 0x093C: 0x2169, 0x0944: 0x234B,
         0x0962: 0x234C, 0x0963: 0x234D}
FORMS = {"reph": 0x2270, "rakar": 0x2271, "rakar.below": 0x2272}        # marks without a code
HALF = [0x33, 0x34, 0x35, 0x36, 0x38, 0x3A, 0x3B, 0x3C, 0x41, 0x42, 0x43, 0x45, 0x46, 0x47, 0x48, 0x49, 0x4A,
        0x4B, 0x4C, 0x4D, 0x4E, 0x51, 0x54, 0x55, 0x56, 0x57]
AKHAND = {"क ष": 0x242E, "ज ञ": 0x2445}
WITH_RA = {"ज": 0x2221, "क": 0x2223, "ग": 0x2224, "त": 0x2225, "प": 0x2226, "फ": 0x2227, "श": 0x2229,
           "स": 0x236E, "ह": 0x2374}
HALF_FORMS = {"क ष": 0x226C, "ज ञ": 0x226D, "त र": 0x2264, "श र": 0x2269}
CONJUNCTS = {
    "त त": 0x2461, "त न": 0x2462, "क त": 0x2428, "क न": 0x2429, "क म": 0x242A, "क य": 0x242B, "क ल": 0x242C,
    "क व": 0x242D, "घ न": 0x242F, "च च": 0x2441, "ञ च": 0x2446, "ञ ज": 0x2447, "ध न": 0x2476, "न न": 0x2477,
    "प त": 0x2478, "प न": 0x2479, "प ल": 0x247A, "ब न": 0x247B, "ब ब": 0x247C, "ब व": 0x247D, "भ न": 0x247E,
    "म न": 0x2350, "म ल": 0x2351, "ल ल": 0x2360, "व न": 0x2361, "व व": 0x2362, "श च": 0x2363, "श न": 0x2364,
    "श ल": 0x2366, "श व": 0x2367, "ष ट": 0x236B, "ष ठ": 0x236C, "स न": 0x236D,
    # These first letters have no half form.
    "ङ क": 0x2439, "ङ ख": 0x243A, "ङ ग": 0x243B, "ङ घ": 0x243C, "ङ न": 0x243E, "ङ म": 0x243F, "ङ य": 0x2440,
    "छ य": 0x2443, "ट क": 0x2448, "ट ट": 0x2449, "ट ठ": 0x244A, "ट य": 0x244B, "ठ य": 0x244C, "ड ग": 0x2450,
    "ड घ": 0x2451, "ड ड": 0x2452, "ड म": 0x2453, "ड य": 0x2454, "ढ य": 0x2460, "द ग": 0x246C, "द घ": 0x246D,
    "द द": 0x246E, "द ध": 0x246F, "द न": 0x2470, "द ब": 0x2471, "द भ": 0x2472, "द म": 0x2473, "द य": 0x2474,
    "द व": 0x2475, "ह ण": 0x2370, "ह न": 0x2371, "ह म": 0x2372, "ह य": 0x2373, "ह ल": 0x2375, "ह व": 0x2376,
    "द ध य": 0x2464, "द भ य": 0x2465, "द व य": 0x2467}
WITH_VOWEL = {"र ु": 0x222C, "र ू": 0x222D, "ह ृ": 0x2352}
ROUND_FOOT = "छटठडढ"                              # ra hangs below these as an angle
UNI_ONLY = [0x0965, 0x0970]                     # from ind24-uni


def read(name):
    out, rows = {}, None
    with open(os.path.join(SRC, name), encoding="latin-1") as fh:
        for line in fh:
            w = line.split()
            if not w:
                continue
            if w[0] == "ENCODING":
                code = int(w[1])
            elif w[0] == "DWIDTH":
                dw = int(w[1])
            elif w[0] == "BBX":
                bw, bh, bx, by = map(int, w[1:])
            elif w[0] == "BITMAP":
                rows = []
            elif w[0] == "ENDCHAR":
                im = np.zeros((ROWS, dw), bool)
                for y, r in enumerate(rows):
                    for x in range(bw):
                        if int(r, 16) >> (len(r) * 4 - 1 - x) & 1 and bx + x < dw:
                            im[ASCENT - by - bh + y, bx + x] = True
                if im.any():
                    out[code] = im
                rows = None
            elif rows is not None:
                rows.append(w[0])
    return out


NARROW, BROAD, UNICODE = read("ind1c24-mule.bdf"), read("ind24-mule.bdf"), read("ind24-uni.bdf")


REACH = [0x093F, 0x0940, 0x0949, 0x094A, 0x094B, 0x094C]       # vowel signs that arch over a neighbour
DOTTED = {0x0958: 0x2133, 0x0959: 0x2134, 0x095A: 0x2135, 0x095B: 0x213A, 0x095E: 0x2149}


def uni(u):
    return f"uni{u:04X}"


def reaching(u):
    """A vowel sign whose stem stands in the middle one of three cells."""
    im = UNICODE[u]
    stem = int(np.nonzero(im[14])[0][-1])       # right column of its upright stroke
    out = np.zeros((ROWS, 36), bool)
    left = 12 + 6 + (u == 0x093F) - stem
    for y, x in zip(*np.nonzero(im)):
        out[y, left + x] = True
    out[8:10, 12:24] = True
    return out


def dotted(code):
    """A letter with a dot below that keeps clear of it."""
    im = (NARROW.get(code) if code in NARROW else BROAD[code]).copy()
    x = 2 if im.shape[1] == 12 else 8
    im[23, x:x + 3] = im[22:25, x + 1] = True
    return im


def plan():
    """{glyph name: (picture, cells)}; marks have 0 cells, or -2 after a two-cell letter.
    3 is one cell wide, but may reach over its neighbours."""
    out = {}

    def add(name, code):
        im = NARROW.get(code)
        out[name] = (im, 1) if im is not None else (BROAD[code], 2)
    for u, code in LETTERS.items():
        add(uni(u), code)
    for u in REACH:
        out[uni(u)] = reaching(u), 3
    for u, code in DOTTED.items():
        im = dotted(code)
        out[uni(u)] = im, im.shape[1] // 12
    for u in UNI_ONLY:
        im = UNICODE[u]
        x = np.nonzero(im.any(0))[0]
        mid = (x[0] + x[-1] + 1) // 2
        out[uni(u)] = np.pad(im, ((0, 0), (6, 6)))[:, mid:mid + 12], 1
    for i in HALF:
        add(half(0x2100 + i), 0x2200 + i)
    for text, code in {**AKHAND, **CONJUNCTS, **WITH_VOWEL}.items():
        add(joined(text), code)
    for text, code in WITH_RA.items():
        add(joined(text + " र"), code)
    for text, code in HALF_FORMS.items():
        add(joined(text) + ".half", code)
    for name, code in {**{uni(u): c for u, c in MARKS.items()}, **FORMS}.items():
        out[name] = NARROW[code], 0
        out[name + ".w"] = BROAD[code], -2
    return out


BY_CODE = {c: u for u, c in LETTERS.items()}


def half(code):
    return uni(BY_CODE[code]) + ".half"


def joined(text):
    return "deva_" + "_".join(f"{ord(c):04X}" for c in text.split())


STORED = 64                                     # the Pixel fonts store pictures up to this size
HEADLINE = 13.0                                 # height of the headline's middle, in source pixels


# --- centre lines -----------------------------------------------------------

def lines(im):
    """Centre lines, x from the left edge and y up from the baseline, in source pixels."""
    h, w = im.shape
    side = 8
    wide = np.pad(im, ((2, 2), (side, side)))
    for y in range(h):                          # let the headline run on into the next cell
        if im[y, 0] and im[y, :3].all():
            wide[y + 2, :side] = True
        if im[y, -1] and im[y, -3:].all():
            wide[y + 2, -side:] = True
    big = np.kron(wide, np.ones((4, 4), bool))  # finer, so that the middle is exact
    ink = thin(big)
    ys, xs = np.nonzero(ink)
    pts = {(int(x), int(-y)) for x, y in zip(xs, ys)}
    while True:                                 # cut the spurs that thinning leaves
        parts = chains(pts)
        ends = {}
        for line in parts:
            for p in {line[0], line[-1]}:
                ends[p] = ends.get(p, 0) + 1
        spurs = [line for line in parts if len(line) < 7 and line[0] != line[-1]
                 and sorted((ends[line[0]] > 1, ends[line[-1]] > 1)) == [False, True]]
        if not spurs:
            break
        line = min(spurs, key=len)
        pts -= set(line) - {p for p in (line[0], line[-1]) if ends[p] > 1}
    out = []
    for line in parts:
        line = simpler(line, 2.6)
        line = [((x + .5) / 4 - side, ASCENT + 2 - (.5 - y) / 4) for x, y in line]
        line = [(x, HEADLINE if abs(y - HEADLINE) < .8 else y) for x, y in line]
        for end, near in ((0, 1), (-1, -2)):    # stand stems upright
            (x, y), (x1, y1) = line[end], line[near]
            if abs(x - x1) < .8 and abs(y - y1) > 3:
                if y == HEADLINE:
                    line[near] = x, y1
                else:
                    line[end] = x1, y
        out.append(line)
    return out, w


def smooth(line):
    """Points as (point, bent) for quadratic curves: gentle bends are rounded, corners stay."""
    out = [(line[0], False)]
    for a, b, c in zip(line, line[1:], line[2:]):
        u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        turn = abs(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))
        out.append((b, turn < 100))
    out.append((line[-1], False))
    return out


def segments(line):
    """[(start, control or None, end)]"""
    pts, out = smooth(line), []
    at = pts[0][0]
    for i in range(1, len(pts)):
        p, bent = pts[i]
        if not bent:
            out.append((at, None, p))
            at = p
            continue
        near = lambda q, reach: (p[0] + (q[0] - p[0]) * reach, p[1] + (q[1] - p[1]) * reach)
        before = near(pts[i - 1][0], .5)
        after = near(pts[i + 1][0], .5)
        if before != at:
            out.append((at, None, before))
        out.append((before, p, after))
        at = after
    return out




def outline(name, bold):
    """The glyph as a path, 2048 units per em; marks reach back over the letter before."""
    im, cells = PLAN[name]
    parts, w = LINES[name]
    back = {0: 1024, 3: 1024, -2: 2048}.get(cells, 0)
    pen_x, pen_y = (144, 112) if bold else (86, 72)
    squeeze = pen_x / pen_y                     # an oval pen: upright strokes are heavier
    out = Path()
    for line in parts:
        p = Path()
        pen = p.getPen(glyphSet=None)
        f = lambda q: ((q[0] * UNIT) / squeeze, q[1] * UNIT)
        segs = segments(line)
        pen.moveTo(f(segs[0][0]))
        for a, c, b in segs:
            pen.lineTo(f(b)) if c is None else pen.qCurveTo(f(c), f(b))
        pen.endPath()
        p.stroke(pen_y, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4)
        p.convertConicsToQuads()
        out = op(out, p, PathOp.UNION, fix_winding=True)
    q = Path()
    out.draw(TransformTo(q, squeeze, -back))
    q.simplify(fix_winding=True, clockwise=True)
    frame = Path()
    pen = frame.getPen(glyphSet=None)
    lo, hi = -back, w * UNIT - back
    if cells <= 0:
        lo, hi = lo - 60, hi + 60
    pen.moveTo((lo, -300)); pen.lineTo((lo, 1900)); pen.lineTo((hi, 1900)); pen.lineTo((hi, -300)); pen.closePath()
    if cells != 3:
        q = op(q, frame, PathOp.INTERSECTION, fix_winding=True)
    q.simplify(fix_winding=True, clockwise=True)
    q.convertConicsToQuads()
    return q


def TransformTo(path, sx, dx):
    from fontTools.pens.transformPen import TransformPen
    return TransformPen(path.getPen(glyphSet=None), (sx, 0, 0, 1, dx, 0))


def pixels(name, ppem, cell, height, ascent, bold, square=False):  # square: above 22 px
    """The glyph as a picture of whole cells, drawn with a one-pixel pen."""
    parts, w = (TIDY if square else LINES)[name]
    cells = w // 12
    s = ppem / 24
    ink = set()
    head = round(HEADLINE * s - .5)
    for line in parts:
        for a, c, b in segments(line):
            def place(q):
                x = q[0] * cell / 12 - .5
                y = q[1] * s - .5
                # Keep the headline and what lies near it on whole pixels.
                if abs(q[1] - HEADLINE) < .8:
                    y = head
                elif q[1] < HEADLINE:
                    y = head - (HEADLINE - q[1]) * s
                else:
                    y = head + (q[1] - HEADLINE) * s
                return x, y
            how = place(c) if c else "-"
            ink |= set(walk(curve(place(a), how, place(b))))
    if PLAN[name][1] == 3:                      # its headline ends with the cell
        ink = {(x, y) for x, y in ink if y != head or cell <= x < 2 * cell}
    if bold and square:                         # large sizes: two pixels in all directions
        ink = {(x + i, y + j) for x, y in ink for i in (0, 1) for j in (0, 1)}
        bold = False
    im = np.zeros((height, cells * cell), bool)
    for x, y in ink:
        row = ascent - 1 - y
        if 0 <= row < height and 0 <= x < cells * cell:
            im[row, x] = True
    if bold:
        right = np.zeros_like(im)
        right[:, 1:] = im[:, :-1]
        after = np.zeros_like(im)
        after[:, :-1] = im[:, 1:]
        im = im | (right & ~after)
    return im


PLAN = plan()
LINES = {name: lines(im) for name, (im, _) in PLAN.items()}


CRESCENT = {name: 6 if cells == 0 else 17 for name, (_, cells) in PLAN.items() if name.split(".")[0] == "uni0901"}
MARK_NAMES = {name for name, (_, cells) in PLAN.items() if cells <= 0}


def tidied(name):
    """The centre lines for sizes above 22 px: pieces of one stroke stand in line, and the headline
    reaches the edges of the cell."""
    parts, w = LINES[name]
    cells = PLAN[name][1]
    lo, hi = (12, 24) if cells == 3 else (0, w)
    knots, out, dots = [], [], []
    if name in CRESCENT:                        # too small in the source to follow
        mid = CRESCENT[name]
        parts = [[(mid - 3.5, 18.6), (mid - 2, 16.4), (mid + 2, 16.4), (mid + 3.5, 18.6)], [(mid, 19), (mid, 19.4)]]
    if name in MARK_NAMES:
        parts = [[(min(max(x, 0), w), y) for x, y in line] for line in parts]
    for line in parts:
        x, y = zip(*line)
        ends = {line[0], line[-1]}
        if max(x) - min(x) < 3 and max(y) - min(y) < 3 and not any(
                math.dist(p, q) < 1 for p in ends for other in parts if other is not line for q in other):
            x, y = (max(x) + min(x)) / 2, (max(y) + min(y)) / 2
            dots += [[(x - .4, y + i * .16), (x + .4, y + i * .16)] for i in range(-3, 4)]
            continue
        new = []                                # ends that nearly meet, meet
        for i, (x, y) in enumerate(line):
            if i in (0, len(line) - 1):
                near = [k for k in knots if abs(k[0] - x) < 1 and abs(k[1] - y) < 1]
                x, y = near[0] if near else (x, y)
                if not near:
                    knots.append((x, y))
            new.append((x, y))
        line = new
        for end, near in ((0, 1), (-1, -2)):    # feet of stems stand upright
            (x, y), (x1, y1) = line[end], line[near]
            if y < 2 and abs(x - x1) < 1.3 and y1 - y > 2:
                line = [*line[:-1], (x1, y)] if end else [(x1, y), *line[1:]]
        out.append(line)
    out = [[(x / 8, y / 8) for x, y in line] for line in straight([[(x * 8, y * 8) for x, y in li] for li in out])]
    for line in out:
        level = all(abs(y - HEADLINE) < .8 for _, y in line)
        for i, (x, y) in enumerate(line):
            if abs(y - HEADLINE) < .8:
                if level and i in (0, len(line) - 1):
                    x = lo if x < lo + 1.6 else hi if x > hi - 1.6 else x
                line[i] = x, HEADLINE
    return out + dots, w


TIDY = {name: tidied(name) for name in PLAN}


def skeleton(name):
    """The centre lines with straight pieces, 2048 units per em, for the Pixel fonts."""
    cells = PLAN[name][1]
    parts, w = TIDY[name]
    back = {0: 1024, 3: 1024, -2: 2048}.get(cells, 0)
    out = []
    for line in parts:
        points = [line[0]]
        for a, c, b in segments(line):
            for t in (1,) if c is None else (.25, .5, .75, 1):
                points.append(b if c is None else tuple(
                    (1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip(a, c, b)))
        lo, hi = (12, 24) if cells == 3 and all(p[1] == HEADLINE for p in points) else (0, w)
        points = [(min(max(x, lo), hi) * UNIT - back, y * UNIT) for x, y in points]
        points = [p for i, p in enumerate(points) if not i or p != points[i - 1]]
        if len(points) > 1:
            out.append(points)
    return out


def groups(bold, strikes, Group, from_path, bar_glyph=None, cropped=None):
    """One group for each width: one cell, two cells, marks for one and for two.
    With bar_glyph (Pixel fonts), strokes stay one pixel wide (two in bold) in all sizes."""
    out = []
    for cells in (1, 3, 2, 0, -2):
        names = [n for n, (_, c) in PLAN.items() if c == cells]
        advance, span, left = {1: (1, 1, 0), 3: (1, 3, -1), 2: (2, 2, 0), 0: (0, 1, -1), -2: (0, 2, -2)}[cells]
        g = Group(names, 1024 * advance)
        g.outlines = [bar_glyph(skeleton(n)) if bar_glyph else from_path(outline(n, bold)) for n in names]
        for ppem, (cell, height, ascent) in strikes.items():
            if ppem > 22:
                if bar_glyph and ppem <= STORED:
                    g.cropped[ppem] = [cropped(pixels(n, ppem, cell, height, ascent, bold, True), ascent,
                                               advance * cell, left * cell) for n in names]
                continue
            g.bitmaps[ppem] = (span * cell, height, left * cell, ascent, advance * cell, ("deva", cells, ppem),
                               [np.packbits(pixels(n, ppem, cell, height, ascent, bold).reshape(-1)).tobytes()
                                for n in names])
        out.append(g)
    return out


# --- joining rules ------------------------------------------------------------

def feature_text():
    v = uni(0x094D)
    g = lambda c: uni(ord(c))
    sub = lambda parts, name: f"    sub {' '.join(parts)} by {name};"
    nukta = [sub([uni(a), uni(0x093C)], uni(b)) for a, b in (
        (0x0915, 0x0958), (0x0916, 0x0959), (0x0917, 0x095A), (0x091C, 0x095B), (0x0921, 0x095C), (0x0922, 0x095D),
        (0x092B, 0x095E), (0x092F, 0x095F), (0x0928, 0x0929), (0x0930, 0x0931), (0x0933, 0x0934))]
    akhand = [sub([g(t[0]), v, g(t[2])], joined(t)) for t in AKHAND]
    ra = g("र")
    with_ra = [sub([g(c), v, ra], joined(c + " र")) for c in WITH_RA]
    halves = [sub([joined(t), v], joined(t) + ".half") for t in HALF_FORMS]
    halves += [sub([uni(BY_CODE[0x2100 + i]), v], half(0x2100 + i)) for i in HALF]
    has_half = {uni(BY_CODE[0x2100 + i]) for i in HALF}
    conj = []
    for t in sorted(CONJUNCTS, key=len, reverse=True):
        cs = t.split()
        parts = []
        for c in cs[:-1]:
            parts += [g(c) + ".half"] if g(c) in has_half else [g(c), v]
        conj.append(sub(parts + [g(cs[-1])], joined(t)))
    vowels = [sub([g(t[0]), g(t[2])], joined(t)) for t in WITH_VOWEL]
    marks = [n for n, (_, c) in PLAN.items() if c == 0]
    wide = [n for n, (_, c) in PLAN.items() if c == 2]
    narrow = [n for n, (_, c) in PLAN.items() if c in (1, 3)]
    text = f"""
@DEVA_MARKS = [{' '.join(marks)}];
@DEVA_MARKS_W = [{' '.join(n + '.w' for n in marks)}];
@DEVA_WIDE = [{' '.join(wide)}];
@DEVA_FOOT = [{' '.join(g(c) for c in ROUND_FOOT)}];
lookup DEVA_TO_WIDE {{ sub @DEVA_MARKS by @DEVA_MARKS_W; }} DEVA_TO_WIDE;
lookup DEVA_TO_BELOW {{ sub rakar by rakar.below; }} DEVA_TO_BELOW;
"""
    body = {
        "nukt": nukta, "akhn": akhand, "rphf": [sub([ra, v], "reph")], "rkrf": with_ra,
        "blwf": [sub([v, ra], "rakar")], "half": halves, "cjct": conj, "pres": [], "blws": vowels,
        "psts": ["    lookup DEVA_FOOT_RA { sub @DEVA_FOOT rakar' lookup DEVA_TO_BELOW; } DEVA_FOOT_RA;",
                 "    lookup DEVA_WIDE_MARKS { sub [@DEVA_WIDE @DEVA_MARKS_W] @DEVA_MARKS' lookup DEVA_TO_WIDE; "
                 "} DEVA_WIDE_MARKS;"],
    }
    for tag, rules in body.items():
        if rules:
            text += f"feature {tag} {{\n  script dev2;\n" + "\n".join(rules) + f"\n}} {tag};\n"
    text += f"""table GDEF {{
  GlyphClassDef [{' '.join(narrow + wide)}], , [@DEVA_MARKS @DEVA_MARKS_W], ;
}} GDEF;
"""
    return text
