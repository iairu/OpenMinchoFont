#!/usr/bin/env python3
"""Add Cyrillic and the rest of the Latin letters to the pixel sizes from 10 to 22 px.

The first step of the build. It takes the starting font in tools/base (Open Mincho
Mono Crisp 1.006, whose characters all stay as they are) and writes "Open Mincho Mono
Crisp.ttf" with more letters, from which every other font is then built.

Accented letters are the existing letters with the existing accents. New accents and
the Cyrillic letters up to 14 px come from misc-fixed (public domain). The other new
letters are drawn from the centre lines in strokes_world.py. No MS Mincho data.

Usage: python3 tools/build_letters.py   (in the build folder, see build_all.py)
"""
import copy
import os
import unicodedata

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables.E_B_D_T_ import ebdt_bitmap_format_5

import build_one_pixel
from kana import SRC
from strokes import S
from strokes_world import LETTERS, SAME

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "base", "Open Mincho Mono Crisp 1.006, small sizes.ttf")
OUT = "Open Mincho Mono Crisp.ttf"
NOTICE = (" Latin letters for more languages, Vietnamese and Cyrillic added 2026-12-31 (version 3.000), "
          "drawn for this font from its own letters and accents, new centre lines, and misc-fixed.")

LATIN = [c for c in range(0x100, 0x180)] + [0x192, 0x1A0, 0x1A1, 0x1AF, 0x1B0, 0x218, 0x219, 0x21A, 0x21B,
         0x1E80, 0x1E81, 0x1E82, 0x1E83, 0x1E84, 0x1E85, 0x1E9E, 0x1EF2, 0x1EF3] + list(range(0x1EA0, 0x1EFA))
LATIN += range(0x1CD, 0x1DD)                    # Pinyin
CYRILLIC = list(range(0x400, 0x460)) + [0x490, 0x491]
NEW = sorted({*LATIN, *CYRILLIC})

FIXED = {10: "5x8", 11: "6x13", 12: "6x13", 13: "7x14", 14: "7x14"}
ACCENTS = {10: "6x13", 11: "6x13", 12: "6x13", 13: "6x13", 14: "6x13", 15: "8x13", 16: "8x13",
           17: "9x18", 18: "9x18", 19: "9x18", 20: "9x18", 21: "9x18", 22: "9x18"}
BELOW = {"\u0323", "\u0326", "\u0327", "\u0328", "\u0331"}
# Where the font already has an accent, it is taken from one of these.
SAMPLES = {"\u0300": "èÈ", "\u0301": "éÉ", "\u0302": "êÊ", "\u0303": "ñÑ", "\u0308": "ëË", "\u030a": "ůŮ",
           "\u030b": "őŐ", "\u030c": "ěĚ", "\u0307": "żŻ"}


def fixed(name):
    out, enc, rows = {}, 0, None
    with open(os.path.join(SRC, "misc-fixed", name + ".bdf"), encoding="latin-1") as fh:
        for line in fh:
            w = line.split()
            if w[0] == "ENCODING":
                enc = int(w[1])
            elif w[0] == "BBX":
                bw, bh, bx, by = map(int, w[1:])
            elif w[0] == "BITMAP":
                rows = []
            elif w[0] == "ENDCHAR":
                out[chr(enc)] = {(bx + x, by + bh - 1 - y) for y, r in enumerate(rows) for x in range(bw)
                                 if int(r, 16) >> (len(r) * 4 - 1 - x) & 1}
                rows = None
            elif rows is not None:
                rows.append(w[0])
    return out


def pieces(ink):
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
    return out


def top(ink):
    return max(y for _, y in ink) + 1


def move(ink, dx=0, dy=0):
    return {(x + dx, y + dy) for x, y in ink}


def row(ink, y):
    return {x for x, q in ink if q == y}


def middle(ink):
    xs = [x for x, _ in ink]
    return (min(xs) + max(xs)) / 2


def height_changed(ink, height):
    """Repeat or drop rows of a letter on the baseline, where it shows least."""
    ink = set(ink)
    while top(ink) != height:
        h, grow = top(ink), top(ink) < height
        def cost(y):                            # a row that looks like its neighbour
            return (min(len(row(ink, y) ^ row(ink, y + d)) for d in (-1, 1)), abs(y - h * .45))
        y = min(range(1, h - 1), key=cost)
        if grow:
            ink = {(x, q + (q >= y)) for x, q in ink} | {(x, y) for x in row(ink, y)}
        else:
            ink = {(x, q - (q > y)) for x, q in ink if q != y}
    return ink


class Size:
    """All letters of one pixel size, as sets of pixels with y counted up from the baseline."""

    def __init__(self, ppem, have, cell, roof):
        self.ppem, self.have, self.cell, self.roof = ppem, have, cell, roof
        self.xh, self.cap = top(have["x"]), top(have["H"])
        self.fixed = fixed(FIXED[ppem]) if ppem in FIXED else None
        self.accents = fixed(ACCENTS[ppem])
        self.pen = build_one_pixel.LinePen("", {})
        self.pen.set_size(ppem)
        self.pen.cell = cell
        self.pen.highest = roof - 1
        low = min(y for _, y in have["p"])
        self.floor = min(low, -1)
        self.pen.knots = [(-29, low), (0, 0), (90, self.xh - 1), (133, self.cap - 1), (172, roof - 1)]
        have["\u0131"] = {p for p in have["i"] if p[1] < self.xh}
        have["\u0237"] = {p for p in have["j"] if p[1] < self.xh}

    def mark(self, m, upper):
        """An accent as pixels, lying on row 0, with its middle and its distance from the letter."""
        if m in SAMPLES:
            char = SAMPLES[m][upper]
            base = unicodedata.normalize("NFD", char)[0]
            whole = self.have[char]
            if upper:
                parts = pieces(whole)
                body = max(parts, key=len)
                ink = whole - body
            else:
                body = {p for p in self.have[base] if p in whole and p[1] < self.xh}
                ink = {p for p in whole if p[1] >= self.xh}
            if ink:
                low = min(y for _, y in ink)
                return move(ink, dy=-low), middle(body), max(low - top(body), 0)
        if self.ppem >= 15 and len(m) == 2 and m[1] in "\u0300\u0301":
            # A small circumflex or breve with the tone at its upper right.
            first = {(0, 0), (1, 1), (2, 0)} if m[0] == "\u0302" else {(0, 1), (1, 0), (2, 0), (3, 1)}
            x = max(x for x, _ in first) + 1
            tone = {(x + 1, 1), (x + 2, 2)} if m[1] == "\u0301" else {(x + 1, 2), (x + 2, 1)}
            return first | tone, 2.5, 1
        if len(m) > 1 or m not in SAMPLES:
            sample = "s" if m == "\u0326" else "a" if m[0] == "\u0306" else "e"
            composed = unicodedata.normalize("NFC", sample + m)
            glyph = self.accents[composed]
            ink = glyph - self.accents[sample]
            if m not in BELOW:
                ink = {p for p in ink if p[1] >= top(self.accents[sample])}
                low = min(y for _, y in ink)
                return move(ink, dy=-low), middle(self.accents[sample]), 1
            return ink, middle(self.accents[sample]), 0
        return self.mark(m, False)

    def letter(self, char):
        """An unaccented letter."""
        char = SAME.get(char, char)
        if char in self.have:
            return self.have[char]
        if self.fixed and 0x400 <= ord(char) < 0x500:
            ink = self.fixed[char]
            tall = top(ink)
            plain = self.fixed["\u0438" if char.islower() else "\u0418"]
            goal = self.xh if char.islower() else self.cap
            if tall == top(plain):
                ink = height_changed(ink, goal)
            else:                               # with an ascender
                ink = height_changed(ink, min(goal + tall - top(plain), self.roof))
            return ink
        text = S[char]
        if self.cell < 8 or char in "шщШЩ" or char in "жЖмМлЛ" and self.cell < 10:   # no room for serifs
            text = ";".join(s for s in text.split(";") if s.strip()[0] not in "=<>") or text
        ink = self.pen.strokes(text)
        return {p for p in ink if 0 <= p[0] < self.cell}

    def ogonek(self, ink):
        """A small hook at the foot of the letter's last stroke."""
        foot = sorted(row(ink, 0))
        x = min(foot[-1], self.cell - 2)
        deep = -self.floor
        if self.ppem < 15:
            return {(x - 1, -1), (x, -2)} if deep >= 2 else {(x, -1)}
        return {(x - 1, -1), (x - 2, -2), (x - 1, -3 if deep >= 3 else -2), (x, -3 if deep >= 3 else -2)}

    def draw(self, char):
        if SAME.get(char, char) in self.have:
            return self.have[SAME.get(char, char)]
        base, *marks = unicodedata.normalize("NFD", char)
        if not marks or char in LETTERS and base == char:
            return self.letter(char)
        if marks[0] == "\u031b":                # the horned letters are drawn whole
            base = unicodedata.normalize("NFC", base + marks.pop(0))
        above = "".join(m for m in marks if m not in BELOW)
        # Two accents of which the second is a tone follow Vietnamese order.
        if base in "ij\u0456\u0458" and above:
            base = "\u0131" if base in "i\u0456" else "\u0237"
        upper = base.isupper()
        ink = self.letter(base)
        out = set(ink)
        if above:
            mark, mid, gap = self.mark(above, upper) if len(above) == 1 or above in STACKS else self.stack(above)
            high = top(mark)
            body = top(ink)
            horned = base in "ƠơƯư"
            if horned:
                body = self.cap if upper else self.xh
            if above == "\u0304":              # keep macrons of neighbours apart
                xs = [x for x, _ in mark]
                if max(xs) - min(xs) > self.cell - 3:
                    mark = {p for p in mark if min(xs) < p[0] < max(xs)}
            room = self.roof - body
            tall = any(p[1] >= self.xh + 1 for p in ink) and not upper and not horned
            if tall and base in "h\u0127lbdk":  # beside or above an ascender
                gap = 0
            gap = min(gap, 1)
            if room < high + gap:
                gap = min(gap, 1)
                if upper or tall:
                    lower = body - max(self.roof - high - gap, round(self.cap * .7))
                    body -= lower
                    out = height_changed(ink, top(ink) - lower)
                    if self.roof - body < high + gap:
                        gap = 0
                        mark = height_changed_top(mark, self.roof - body)
                elif room < high:               # squeeze the accents instead
                    mark = height_changed_top(mark, room)
                    gap = 0
                else:
                    gap = room - high
            dx = round(middle(ink) - mid + .01)
            mark = move(mark, dx, body + gap)
            xs = [x for x, _ in mark]
            mark = move(mark, dx=max(0, -min(xs)) - max(0, max(xs) - self.cell + 1))
            if horned:                          # keep clear of the horn
                near = {(x + a, y + b) for x, y in out if y >= body for a in (-1, 0, 1) for b in (-1, 0, 1)}
                while mark & near and min(x for x, _ in mark) > 0:
                    mark = move(mark, dx=-1)
                mark = {p for p in mark if p not in near}
            out |= {p for p in mark if 0 <= p[0]}
        for m in marks:
            if m == "\u0328":
                out |= self.ogonek(ink)
            elif m == "\u0327":
                out |= self.cedilla(ink)
            elif m in BELOW:
                mark, mid, _ = self.mark(m, upper)
                mark = move(mark, dx=round(middle(ink) - mid + .01))
                low = min(min(y for _, y in ink), 0)
                deep = min(y for _, y in mark)
                mark = move(mark, dy=low)
                if deep + low < self.lowest:
                    mark = move(mark, dy=self.lowest - deep - low)
                if m == "\u0323":               # a dot of the usual size
                    y = max(low - 2, self.lowest)
                    c = round(middle(ink) + .01)
                    wide = 2 if self.cell > 8 else 1
                    mark = {(c + i, y) for i in range(wide)}
                    if y + 1 == low and row(out, low) & {c - 1, c, c + 1} and y > self.lowest:
                        mark = move(mark, dy=-1)
                out |= mark
        return out

    def cedilla(self, ink):
        tail = {p for p in self.have["ç"] if p[1] < 0}
        return move(tail, dx=round(middle(ink) - middle(self.have["c"])))

    def stack(self, marks):
        """Two accents that never occur together in misc-fixed: one above the other."""
        a, mid, gap = self.mark(marks[0], False)
        b, mid_b, _ = self.mark(marks[1], False)
        b = move(b, round(mid - mid_b), top(a) + 1)
        return a | b, mid, gap


STACKS = {a + b for a in "\u0302\u0306" for b in "\u0300\u0301\u0303\u0309"}


def height_changed_top(mark, height):
    """Drop rows from stacked accents that need too much room."""
    while top(mark) > height:
        h = top(mark)
        y = min(range(h), key=lambda y: (len(row(mark, y)), y == 0, y == h - 1))
        mark = {(x, q - (q > y)) for x, q in mark if q != y}
    return mark


def sizes(font):
    cmap = font.getBestCmap()
    for strike, data in zip(font["EBLC"].strikes, font["EBDT"].strikeData):
        table = strike.indexSubTables[0]
        m = table.metrics
        have = {}
        for u, n in cmap.items():
            bits = "".join(f"{b:08b}" for b in data[n].imageData)
            have[chr(u)] = {(i % m.width, m.horiBearingY - 1 - i // m.width)
                            for i, b in enumerate(bits[:m.width * m.height]) if b == "1"}
        size = Size(strike.bitmapSizeTable.ppemY, have, m.width, m.horiBearingY)
        size.lowest = m.horiBearingY - m.height
        yield strike, data, table, size


def main():
    font = TTFont(BASE, recalcTimestamp=False)
    old = set(font.getBestCmap())
    add = [u for u in NEW if u not in old]
    names = ["uni%04X" % u for u in add]
    font["glyf"], font["hmtx"], font["EBDT"]
    order = font.getGlyphOrder()
    first = len(order)
    drawn = []
    for strike, data, table, size in sizes(font):
        m = table.metrics
        for u, n in zip(add, names):
            ink = size.draw(chr(u))
            lost = {p for p in ink if not (0 <= p[0] < m.width and size.lowest <= p[1] < size.roof)}
            if lost:
                print(size.ppem, chr(u), "cut", len(lost))
            bits = ["0"] * (m.width * m.height)
            for x, y in ink - lost:
                bits[(m.horiBearingY - 1 - y) * m.width + x] = "1"
            bits += "0" * (-len(bits) % 8)
            g = data[n] = ebdt_bitmap_format_5(b"", font)
            g.imageData = int("".join(bits), 2).to_bytes(len(bits) // 8, "big")
        table.names = list(table.names) + names
        table.lastGlyphIndex = first + len(names) - 1
    font.setGlyphOrder(order + names)
    glyf = font["glyf"]
    glyf.glyphOrder = font.getGlyphOrder()
    for n in names:                             # outlines follow in build_smooth.py
        glyf.glyphs[n] = Glyph()
        glyf.glyphs[n].numberOfContours = 0
        font["hmtx"].metrics[n] = (font["hmtx"]["x"][0], 0)
    for t in font["cmap"].tables:
        if t.isUnicode():
            t.cmap.update(zip(add, names))
    o = font["OS/2"]
    o.ulUnicodeRange1 |= 1 << 1 | 1 << 2 | 1 << 3 | 1 << 9 | 1 << 29
    o.ulCodePageRange1 |= 1 << 1 | 1 << 2 | 1 << 4 | 1 << 7 | 1 << 8   # + Cyrillic, Turkish, Baltic, Vietnamese
    o.usLastCharIndex = max(font.getBestCmap())
    for rec in font["name"].names:
        if rec.nameID == 10:
            rec.string = rec.toUnicode() + NOTICE
    font.save(OUT)
    print("added", len(add), "letters")


if __name__ == "__main__":
    main()
