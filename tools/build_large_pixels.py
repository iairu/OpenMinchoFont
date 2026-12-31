#!/usr/bin/env python3
"""Give the four Open Mincho Mono Crisp fonts real pixels above 22 px too.

Up to version 1.004, larger sizes were the 16 px letters enlarged, so one drawn
pixel covered several screen pixels. This draws every size from 23 to LARGEST px
separately, in black and white, and stores it as a bitmap: one drawn pixel is
always one screen pixel. The bitmaps up to 22 px are not changed.

The shapes come from the outlines of the matching Open Mincho Mono style (AR PL
UMing, modified), which also become the outlines of the Crisp font for the sizes
without bitmaps. FreeType's autohinter keeps strokes equally wide within a size.
No MS Mincho data is read or used.

Run it last, after build_styles.py, build_smooth.py and build_smooth_styles.py.
Needs: fonttools freetype-py
Usage: python3 tools/build_large_pixels.py   (in the build folder, see build_all.py)
"""
import copy
import math
import re
import unicodedata
from concurrent.futures import ProcessPoolExecutor

import freetype
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.BitmapGlyphMetrics import SmallGlyphMetrics
from fontTools.ttLib.tables.E_B_D_T_ import ebdt_bitmap_format_2
from fontTools.ttLib.tables.E_B_L_C_ import eblc_index_sub_table_1

from kana import KANA, LARGE_NOTICE, LARGEST_DRAWN, drop_large_sizes, save_both

STYLES = ["", " Bold", " Italic", " Bold Italic"]
VERSION = "3.000"
LARGEST = 128
MONO = (freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_MONO
        | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_FORCE_AUTOHINT)
HINTED = MONO & ~freetype.FT_LOAD_FORCE_AUTOHINT
UNHINTED = HINTED | freetype.FT_LOAD_NO_HINTING
SIDE_CARON = {"\u010f": "d", "\u013e": "l", "\u0165": "t", "\u013d": "L"}
PAIRS = {"\u201c": "\u2018", "\u201d": "\u2019", "\u201e": "\u201a", '"': "'",
         "\u00ab": "\u2039", "\u00bb": "\u203a"}
MIRRORED = {")": "(", "]": "[", "}": "{", ">": "<", "\u203a": "\u2039", "\u00bb": "\u00ab", "\\": "/"}
TURNED = {"\u2018": "\u2019", "\u201c": "\u201d"}
SLANTED = set("()[]{}<>\u2039\u203a\u00ab\u00bb")  # slanted pixel by pixel, so pairs stay aligned
SPECIAL = {*SIDE_CARON, *MIRRORED, *TURNED}      # always drawn from their counterparts
X_HEIGHT, SLANT = 924 / 2048, 4                 # as in build_smooth_styles.py
SMALL_PRINT = "\u2026\u2122\u00a9\u00ae\u00bc\u00bd\u00be"
ABOVE = "\u0300 \u0301 \u0302 \u0303 \u0308 \u030a \u030b \u030c".split()


def render(face, char, how=MONO):
    """One character as a set of pixels (x, y), with y counted up from the baseline."""
    face.load_char(char, how)
    slot, b = face.glyph, face.glyph.bitmap
    data, pitch, left, top = bytes(b.buffer), b.pitch, slot.bitmap_left, slot.bitmap_top
    return {(left + x, top - 1 - y) for y in range(b.rows) for x in range(b.width)
            if data[y * pitch + x // 8] >> (7 - x % 8) & 1}


def render_rows(face, char):
    """The same as crop(render(...)), but much faster."""
    face.load_char(char, MONO)
    slot, b = face.glyph, face.glyph.bitmap
    if not b.rows or not b.width:
        return crop(set())
    data, pitch, width = bytes(b.buffer), b.pitch, b.width
    return (["".join(f"{v:08b}" for v in data[y * pitch:(y + 1) * pitch])[:width]
             for y in range(b.rows)], slot.bitmap_left, slot.bitmap_top)


def count_rows(rows):
    """The number of connected parts, counted from runs of ink in each row."""
    parent, above = [], []

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for row in rows:
        here = []
        for run in re.finditer("1+", row):
            me = len(parent)
            parent.append(me)
            for a, b, other in above:
                if a <= run.end() and b >= run.start():
                    parent[root(other)] = root(me)
            here.append((run.start(), run.end(), me))
        above = here
    return sum(i == p for i, p in enumerate(parent))


def pieces(ink):
    """Connected parts, largest first."""
    left, out = set(ink), []
    while left:
        stack = [left.pop()]
        part = set(stack)
        while stack:
            x, y = stack.pop()
            near = {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & left
            left -= near
            part |= near
            stack.extend(near)
        out.append(part)
    return sorted(out, key=len, reverse=True)


def shifted(ink, dx):
    return {(x + dx, y) for x, y in ink}


def beside(first, second, gap):
    """Move the second shape sideways until exactly `gap` white pixels part the two."""
    right = {}
    for x, y in first:
        for row in (y - 1, y, y + 1):
            right[row] = max(right.get(row, x), x)
    need = [right[y] + gap + 1 - x for x, y in second if y in right]
    return shifted(second, max(need)) if need else second


def centred(ink, like):
    mid = lambda s: min(x for x, _ in s) + max(x for x, _ in s)
    return shifted(ink, round((mid(like) - mid(ink)) / 2))


def split(ink, gap):
    """Part two dots that run together, row by row."""
    out = set()
    for y in {y for _, y in ink}:
        row = [x for x, q in ink if q == y]
        mid = (min(row) + max(row)) / 2
        out |= {(x, y) for x in row if abs(x - mid) > max(gap, 1) / 2 + .01}
    return out


class Pen:
    """Draws one style, keeping apart the parts that the outlines keep apart."""

    def __init__(self, style):
        light = style.replace(" Bold", "")      # its accents leave more room
        self.italic = "Italic" in style
        self.face = freetype.Face(f"Open Mincho Mono{style}.ttf")
        self.light = freetype.Face(f"Open Mincho Mono{light}.ttf")
        self.big = freetype.Face("Open Mincho Mono.ttf")
        self.big.set_pixel_sizes(0, 200)
        self.parts = {}
        self.upright = Pen(style.replace(" Bold Italic", " Bold").replace(" Italic", "")) if self.italic else None

    def set_size(self, ppem):
        self.ppem, self.cell = ppem, (ppem + 1) // 2
        self.gap = max(1, round(ppem / 32))
        for face in (self.face, self.light):
            face.set_pixel_sizes(0, ppem)
        if self.upright:
            self.upright.set_size(ppem)

    def fits(self, ink):
        return self.italic or max(x for x, _ in ink) - min(x for x, _ in ink) < self.cell

    def compose(self, char, ink, count):
        """Redraw a character whose parts touch. Returns None if it is not handled."""
        if char in SIDE_CARON:                  # an apostrophe-like mark at the right
            base = render(self.face, SIDE_CARON[char])
            mark = pieces(render(self.light, "\u013e"))[1]
            if char in "\u0165\u013d":          # these marks have their own height
                own = pieces(render(self.light, char))
                if len(own) > 1:
                    mark = own[1]
            mark = beside(base, mark, self.gap)
            low = min(x for x, _ in base)
            over = max(x for x, _ in mark) + 1 - self.cell
            if self.italic or over <= 0:
                return base | mark
            base, mark = shifted(base, -min(over, low)), shifted(mark, -min(over, low))
            over -= low
            if over > 0:                        # narrow the letter in the middle of its bowl
                cut = round(max(x for x, _ in base) * .35)
                base = {(x if x < cut else x - over, y) for x, y in base
                        if not cut <= x < cut + over}
                mark = shifted(mark, -over)
            return base | mark
        if char in SMALL_PRINT:                 # too fine for heavier strokes
            return render(self.light, char)
        if char in PAIRS:
            one = render(self.face, PAIRS[char])
            return centred(one | beside(one, one, self.gap), ink)
        marks = unicodedata.normalize("NFD", char)[1:]
        if marks and marks in ABOVE or char == "\u00a8":
            light = pieces(render(self.light, char))
            if len(light) > count:
                light = pieces(self.repaired(self.light, char, set().union(*light)))
            base = [] if char == "\u00a8" else [pieces(ink)[0]]
            above = light[len(base):]
            if len(light) == count - 1 and above and marks in ("\u0308", "\u030b", ""):
                above = [split(set().union(*above), self.gap)]
            elif len(light) != count:
                return None
            if base:                            # leave out the heavier accent
                low = min(y for part in above for _, y in part)
                base = [{(x, y) for x, y in base[0] if y < low - 1}]
            return set().union(*base, *above)
        return None

    def draw(self, char):
        """One character. The two halves of a pair always match in height and position."""
        if self.italic and char in SLANTED:
            ink = self.slanted(self.upright.draw(char))
            if char in PAIRS:                   # keep the two chevrons apart
                one = self.draw(PAIRS[char])
                ink = centred(one | beside(one, one, self.gap), ink)
            return ink
        if not self.italic and char in MIRRORED:
            return {(self.cell - 1 - x, y) for x, y in self.draw(MIRRORED[char])}
        if char in TURNED:                      # opening quotes are closing ones turned round
            ink = self.draw(TURNED[char])
            low, high = min(y for _, y in ink), max(y for _, y in ink)
            turned = {(self.cell - 1 - x, low + high - y) for x, y in ink}
            return centred(turned, ink) if self.italic else turned
        return self.draw_one(char)

    def slanted(self, ink):
        middle = X_HEIGHT * self.ppem / 2
        shift = {y: math.floor((y + .5 - middle) / SLANT + .5) for _, y in ink}
        out = {(x + shift[y], y) for x, y in ink}
        for x, y in ink:                        # bridge a rising diagonal at each step
            if (x + 1, y + 1) in ink and shift[y + 1] > shift[y] and not ink & {(x + 1, y), (x, y + 1)}:
                out.add((x + shift[y] + 1, y))
        return out

    def count(self, char):
        """How many separate parts the character should have."""
        if char not in self.parts:
            self.parts[char] = count_rows(render_rows(self.big, char)[0])
        return self.parts[char]

    def repaired(self, face, char, ink):
        """Without hinting a hairline may stay whole, or a wide letter fit its cell."""
        others = [render(face, char, how) for how in (UNHINTED, HINTED)]
        for whole in (True, False):
            for other in others:
                if self.fits(other) and (not whole or len(pieces(other)) == self.count(char)):
                    return other
        return ink

    def cropped(self, char):
        """The character as (rows of 0/1 text, left, top)."""
        if ord(char) not in KANA and char not in SPECIAL and not (self.italic and char in SLANTED):
            rows, left, top = render_rows(self.face, char)
            inside = left >= 0 and left + len(rows[0]) <= self.cell
            if (self.italic or inside) and count_rows(rows) in (0, self.count(char)):
                return rows, left, top          # nothing to mend, which is the usual case
        elif ord(char) in KANA:
            return render_rows(self.face, char)
        return crop(self.draw(char))

    def draw_one(self, char):
        cell = self.cell
        ink = render(self.face, char)
        if not ink:
            return ink
        count = self.count(char)
        found = len(pieces(ink))
        if char in SIDE_CARON or found < count:
            ink = self.compose(char, ink, count) or ink
        elif found > count or not self.fits(ink):
            ink = self.repaired(self.face, char, ink)
        if not self.italic:                     # rounding must not leave the cell
            low, high = min(x for x, _ in ink), max(x for x, _ in ink)
            ink = shifted(ink, max(-low, 0) or max(min(cell - 1 - high, 0), -low))
            ink = {p for p in ink if p[0] < cell}
        return ink


def crop(ink):
    """Pixels as (rows of 0/1 text, left, top)."""
    if not ink:
        return ["0"], 0, 1                      # a blank pixel, for spaces
    xs, ys = [x for x, _ in ink], [y for _, y in ink]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    rows = [["0"] * (x1 - x0 + 1) for _ in range(y1 - y0 + 1)]
    for x, y in ink:
        rows[y1 - y][x - x0] = "1"
    return ["".join(r) for r in rows], x0, y1 + 1


def add_strike(font, pen, ppem, chars):
    order = font.getGlyphOrder()
    pen.set_size(ppem)                          # cells are rounded as up to 22 px
    cell = pen.cell
    strike = copy.deepcopy(font["EBLC"].strikes[-1])
    size = strike.bitmapSizeTable
    size.ppemX = size.ppemY = ppem
    data, lefts, rights, tops, bottoms = {}, [], [], [], []
    for name in order:
        char = chars.get(name, "\uffff")        # .notdef: the box that any missing one gives
        advance = cell * 2 if ord(char) in KANA else cell
        rows, left, top = pen.cropped(char)
        g = data[name] = ebdt_bitmap_format_2(b"", font)
        m = g.metrics = SmallGlyphMetrics()
        m.height, m.width, m.Advance = len(rows), len(rows[0]), advance
        m.BearingX, m.BearingY = left, top
        bits = "".join(rows)
        bits += "0" * (-len(bits) % 8)
        g.imageData = int(bits, 2).to_bytes(len(bits) // 8, "big")
        lefts.append(left)
        rights.append(advance - left - m.width)
        tops.append(top)
        bottoms.append(top - len(rows))
    sub = eblc_index_sub_table_1(b"", font)
    sub.indexFormat, sub.imageFormat, sub.names = 1, 2, list(order)
    sub.firstGlyphIndex, sub.lastGlyphIndex = 0, len(order) - 1
    strike.indexSubTables = [sub]
    line = size.hori
    em, info = font["head"].unitsPerEm, font["hhea"]
    line.ascender = round(info.ascent * ppem / em)
    line.descender = line.ascender - ppem
    line.widthMax = max(g.metrics.width for g in data.values())
    line.minOriginSB, line.minAdvanceSB = min(lefts), min(rights)
    line.maxBeforeBL, line.minAfterBL = max(tops), min(bottoms)
    font["EBLC"].strikes.append(strike)
    font["EBDT"].strikeData.append(data)


def build(style):
    font = TTFont(f"Open Mincho Mono Crisp{style}.ttf", recalcTimestamp=False)
    path = f"Open Mincho Mono{style}.ttf"
    smooth = TTFont(path)
    drop_large_sizes(font)
    font["EBDT"]                                # load before sizes are added
    assert font["EBLC"].strikes[-1].bitmapSizeTable.ppemY == LARGEST_DRAWN
    assert font.getGlyphOrder() == smooth.getGlyphOrder()
    for tag in ("glyf", "hmtx", "maxp", "fpgm", "prep", "cvt "):
        if tag in smooth:
            font[tag] = smooth[tag]
    for key in ("sxHeight", "sCapHeight"):
        setattr(font["OS/2"], key, getattr(smooth["OS/2"], key))
    for key in ("underlinePosition", "underlineThickness"):
        setattr(font["post"], key, getattr(smooth["post"], key))
    font["head"].flags = smooth["head"].flags   # whole-pixel sizes

    cmap = font.getBestCmap()
    chars = {name: chr(u) for u, name in cmap.items()}
    pen = Pen(style)
    for ppem in range(LARGEST_DRAWN + 1, LARGEST + 1):
        add_strike(font, pen, ppem, chars)

    old = font["name"].getDebugName(5).split()[-1]
    font["head"].fontRevision = float(VERSION)
    for rec in font["name"].names:
        if rec.nameID in (3, 5):
            rec.string = rec.toUnicode().replace(old, VERSION)
        elif rec.nameID == 10:
            rec.string = rec.toUnicode() + LARGE_NOTICE
    save_both(font, f"Open Mincho Mono Crisp{style}.ttf")
    return style


if __name__ == "__main__":
    with ProcessPoolExecutor() as pool:
        for done in pool.map(build, STYLES):
            print("built Open Mincho Mono Crisp" + done)
