#!/usr/bin/env python3
"""Build Open Mincho Mono Pixel: every stroke is one screen pixel thick at every size.

Up to 22 px it has the bitmaps of the matching Open Mincho Mono Crisp style, whose
strokes are one pixel already. From 23 to 128 px each size is drawn here with a
one-pixel pen along the centre lines in strokes.py. Bold uses a two-pixel pen. Kana
follow the middle of their UMing outlines. Sizes without bitmaps use the outlines of
the Crisp font. No MS Mincho data is read or used.

Run it after build_large_pixels.py. Needs: fonttools freetype-py numpy
Usage: python3 tools/build_one_pixel.py   (in the build folder, see build_all.py)
"""
import math
import re
import unicodedata
from concurrent.futures import ProcessPoolExecutor

import freetype
import numpy as np
from fontTools.ttLib import TTFont

from build_large_pixels import LARGEST, MIRRORED, SLANT, STYLES, TURNED, X_HEIGHT, add_strike, crop
from kana import KANA, LARGE_NOTICE, LARGEST_DRAWN, drop_large_sizes, save_both
from strokes import MARKS, S, changed
from strokes_world import SAME

FAMILY, SOURCE = "Open Mincho Mono Pixel", "Open Mincho Mono Crisp"
VERSION = "3.000"                               # above every font that had this name before
NOTICE = (" Open Mincho Mono Pixel 3.000, made 2026-12-31 from Open Mincho Mono Crisp: bitmaps from 23 to "
          "128 px redrawn with strokes one pixel thick (two in bold), along new centre lines; kana along the "
          "middle of their outlines. Other bitmaps and the outlines are unchanged.")
SERIF = 14
KANA_PPEM = 192                                 # size at which the middle of kana is found


BELOW = "\u0323\u0326\u0327\u0328\u0331"


def drawing(char):
    """Centre lines of any character; accented letters are put together here."""
    if char in S:
        return S[char]
    base, *marks = unicodedata.normalize("NFD", char)
    if marks[0] == "\u031b":                    # the horned letters are drawn whole
        base = unicodedata.normalize("NFC", base + marks.pop(0))
    if char == "\u0123":                        # the comma of this letter stands above it
        return S["g"] + "| 56,132 q:44,122 46,108"
    upper = base.isupper()
    above = [m for m in marks if m not in BELOW]
    if base in SAME:
        base = SAME[base]
    out = S["\u0131" if base == "i" and above else base]
    if base == "j" and above:
        out = out.replace("; *70,118", "")
    lift = 38 if upper or base in "bdhkl" and len(base) == 1 else 0
    if len(above) == 2 and upper:               # a shorter capital under two accents
        out, lift = changed(out, sy=.76), 5
    for m in marks:
        if m == "\u0328":
            out += "; " + MARKS.get(m + base, MARKS["\u0328a"])
        elif m in BELOW:
            if m == "\u0327" and base in "GKLNRklnr":
                m = "\u0326"                    # a comma in Latvian
            aside = 34 if m == "\u0323" and base == "y" else 0
            out += ("; " if m == "\u0327" else "| ") + changed(MARKS[m], dx=aside)
        else:
            second = m == above[-1] and len(above) == 2
            dy = (38 if second else lift) - (4 if m == "\u030a" and lift else 0)
            mark = MARKS[m]
            if len(above) == 2 and second and above[0] in "\u0302\u0306" and m in "\u0300\u0301\u0309":
                mark = changed(mark, dx=22)     # the tone stands at the upper right
            out += "| " + changed(mark, dy=dy)
    return out


def curve(a, how, b):
    """Points from a to b, in pixels, close enough together to miss none."""
    n = max(2, int(3 * (abs(a[0] - b[0]) + abs(a[1] - b[1]))) + 2)
    for i in range(n + 1):
        t = i / n
        if how == "-":
            yield a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        elif how == "h":
            s, c = math.sin(t * math.pi / 2), math.cos(t * math.pi / 2)
            yield a[0] + (b[0] - a[0]) * s, b[1] + (a[1] - b[1]) * c
        elif how == "v":
            s, c = math.sin(t * math.pi / 2), math.cos(t * math.pi / 2)
            yield b[0] + (a[0] - b[0]) * c, a[1] + (b[1] - a[1]) * s
        else:
            yield tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip(a, how, b))


def walk(points):
    """Pixels under a line, one after the other and without corners."""
    out = []
    for x, y in points:
        p = math.floor(x + .5), math.floor(y + .5)
        if not out or out[-1] != p:
            out.append(p)
    i = 1
    while i < len(out) - 1:
        (a, b), (c, d) = out[i - 1], out[i + 1]
        if abs(a - c) <= 1 and abs(b - d) <= 1:
            del out[i]
        else:
            i += 1
    return out


class LinePen:
    """Has the same interface as the Pen in build_large_pixels.py."""

    def __init__(self, style, kana):
        self.bold, self.italic, self.kana = "Bold" in style, "Italic" in style, kana

    def set_size(self, ppem):
        self.ppem, self.cell = ppem, (ppem + 1) // 2
        s = ppem / 200                          # pixels per unit
        top = 2 if self.bold else 1             # the pen reaches this many pixels up
        self.highest = round(.875 * ppem) - top
        self.knots = [(u, round(u * s) - (top if u > 0 else 0)) for u in (-29, 0, 90, 133, 172)]

    def x(self, u):
        span = self.cell - (2 if self.bold else 1)
        return math.floor(u * span / 100 + .5) if u < 50 else (
            span - math.floor((100 - u) * span / 100 + .5) if u > 50 else span // 2)

    def y(self, u):
        for (a, p), (b, q) in zip(self.knots, self.knots[1:]):
            if u <= b or b == 172:
                return min(self.highest, math.floor(p + (u - a) * (q - p) / (b - a) + .5))

    def lean(self, y):
        return (y + .5 - X_HEIGHT * self.ppem / 2) / SLANT if self.italic else 0

    def line(self, points):
        return set(walk((x + self.lean(y), y) for x, y in points))

    def strokes(self, text):
        letter, *accents = [self.part(t) for t in text.split("|")]
        for accent in accents:
            letter |= self.clear(accent, letter)
        return letter

    def clear(self, accent, letter):
        """Move an accent off the letter, or cut it short where there is no room."""
        near = {(x + i, y + j) for x, y in letter for i in (-1, 0, 1) for j in (-1, 0, 1)}
        beside = min(y for _, y in accent) < max(y for _, y in letter) - 2
        roof = round(.875 * self.ppem) - 1
        for _ in range(2):
            if accent & near and beside and max(x for x, _ in accent) < self.cell - 1:
                accent = {(x + 1, y) for x, y in accent}
            elif accent & near and not beside and max(y for _, y in accent) < roof:
                accent = {(x, y + 1) for x, y in accent}
        return accent - near

    def part(self, text):
        ink, dots = set(), set()
        for stroke in text.split(";"):
            stroke = stroke.strip()
            if stroke[0] in "*=<>":
                n = [float(v) for v in stroke[1:].split(",")]
                x, y = self.x(n[0]), self.y(n[1])
                if stroke[0] == "*":            # dots are one pixel larger than strokes
                    size = 3 if self.bold else 2
                    left = (self.cell - size) // 2 if n[0] == 50 else x - size + 1 if n[0] < 50 else x
                    left += (self.bold and n[0] > 50)
                    left = max(0, min(left, self.cell - size)) + math.floor(self.lean(y + size / 2 - .5) + .5)
                    dots |= {(left + i, y + j) for i in range(size) for j in range(size)}
                    continue
                reach = max(1, round((n[2] if len(n) > 2 else SERIF) * self.cell / 100))
                lo = x - reach if stroke[0] != ">" else x
                hi = x + reach if stroke[0] != "<" else x
                span = self.cell - (2 if self.bold else 1)
                ink |= self.line(curve((max(lo, 0), y), "-", (min(hi, span), y)))
                continue
            words = stroke.split()
            at = None
            how = None
            for w in words:
                if w in "-hv":
                    how = w
                elif w.startswith("q:"):
                    how = [float(v) for v in w[2:].split(",")]
                    how = how[0] * (self.cell - 1 - self.bold) / 100, self.free_y(how[1])
                else:
                    u = [float(v) for v in w.split(",")]
                    p = self.x(u[0]), self.y(u[1])
                    if at:
                        ink |= self.line(curve(at, how, p))
                    at = p
        return self.thick(ink) | dots

    def free_y(self, u):
        for (a, p), (b, q) in zip(self.knots, self.knots[1:]):
            if u <= b or b == 172:
                return p + (u - a) * (q - p) / (b - a)

    def thick(self, ink):
        if not self.bold:
            return ink
        full = {(x + i, y + j) for x, y in ink for i in (0, 1) for j in (0, 1)}
        lumps = sum(all((x + i, y + j) in full for i in (0, 1, 2) for j in (0, 1, 2)) for x, y in full)
        if lumps > 14 and self.ppem < 32:        # W, @ and the like: thicken sideways only
            return ink | {(x + 1, y) for x, y in ink}
        return full

    def draw(self, char):
        if ord(char) in KANA:                   # upright in every style
            s = self.ppem / KANA_PPEM
            return self.thick({p for line in self.kana[char]
                    for p in walk(q for a, b in zip(line, line[1:])
                                  for q in curve([v * s for v in a], "-", [v * s for v in b]))})
        if char == "\uffff":
            char = "\u25a1"
        if char == "\u25a1":
            return self.strokes("14,0 - 86,0 - 86,133 - 14,133 - 14,0")
        if char.isspace():
            return set()
        if char in MIRRORED and not self.italic:
            return {(self.cell - 1 - x, y) for x, y in self.draw(MIRRORED[char])}
        if char in MIRRORED:
            left = drawing(MIRRORED[char])
            return self.strokes(re.sub(r"(-?[\d.]+),", lambda m: f"{100 - float(m[1]):g},", left))
        if char in TURNED:
            ink = self.draw(TURNED[char])
            ys = [y for _, y in ink]
            xs = [x for x, _ in ink]
            across = min(xs) + max(xs) if self.italic else self.cell - 1
            return {(across - x, min(ys) + max(ys) - y) for x, y in ink}
        return self.strokes(drawing(char))

    def cropped(self, char):
        return crop(self.draw(char))


# --- the middle of kana ----------------------------------------------------

def thin(im):
    """Zhang and Suen's thinning."""
    im = np.pad(im, 1).astype(np.uint8)
    while True:
        before = im.sum()
        for step in (0, 1):
            n = [np.roll(im, s, (0, 1)) for s in
                 ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]
            count = sum(n)
            turns = sum((n[i] == 0) & (n[(i + 1) % 8] == 1) for i in range(8))
            a, b = ((n[0] * n[2] * n[4], n[2] * n[4] * n[6]) if step == 0
                    else (n[0] * n[2] * n[6], n[0] * n[4] * n[6]))
            im[(im == 1) & (count >= 2) & (count <= 6) & (turns == 1) & (a == 0) & (b == 0)] = 0
        if im.sum() == before:
            return im[1:-1, 1:-1]


def chains(ink):
    """Split a thin shape into lines between its ends and crossings."""
    def near(p):
        x, y = p
        side = [q for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if q in ink]
        return side + [(x + i, y + j) for i in (1, -1) for j in (1, -1)
                       if (x + i, y + j) in ink and (x + i, y) not in ink and (x, y + j) not in ink]
    links = {p: near(p) for p in ink}
    nodes = {p for p, n in links.items() if len(n) != 2}
    out, seen = [], set()

    def follow(p, q):
        line = [p, q]
        while q not in nodes and q != line[0]:
            q = next(r for r in links[q] if r != line[-2])
            line.append(q)
        return line
    for p in sorted(nodes):
        for q in links[p]:
            if (p, q) not in seen:
                line = follow(p, q)
                seen |= {(p, q), (line[-1], line[-2])}
                out.append(line)
    rest = set(ink) - nodes - {p for line in out for p in line}
    while rest:                                 # closed rings
        p = min(rest)
        line = follow(p, links[p][0])
        out.append(line)
        rest -= set(line)
    return out


def simpler(line, slack=.9):
    a, b = np.array(line[0], float), np.array(line[-1], float)
    pts = np.array(line, float)
    d = b - a
    size = np.hypot(*d)
    off = (np.abs(d[0] * (pts[:, 1] - a[1]) - d[1] * (pts[:, 0] - a[0])) / size if size
           else np.hypot(*(pts - a).T))
    i = int(off.argmax())
    if off[i] <= slack or len(line) < 3:
        return [line[0], line[-1]]
    return simpler(line[:i + 1], slack)[:-1] + simpler(line[i:], slack)


def middle(face, char):
    face.load_char(char, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_MONO
                   | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_NO_HINTING)
    slot, b = face.glyph, face.glyph.bitmap
    if not b.rows:
        return []
    bits = np.unpackbits(np.frombuffer(bytes(b.buffer), np.uint8).reshape(b.rows, b.pitch), axis=1)[:, :b.width]
    rows, cols = np.nonzero(thin(bits))
    ink = {(int(x) + slot.bitmap_left, slot.bitmap_top - 1 - int(y)) for y, x in zip(rows, cols)}
    while True:                                 # cut the short spurs that thinning leaves
        lines = chains(ink)
        ends = {}
        for line in lines:
            for p in {line[0], line[-1]}:
                ends[p] = ends.get(p, 0) + 1
        spurs = [line for line in lines if len(line) < KANA_PPEM * .06 and line[0] != line[-1]
                 and sorted((ends[line[0]] > 1, ends[line[-1]] > 1)) == [False, True]]
        if not spurs:
            return [simpler(line) for line in lines]
        line = min(spurs, key=len)
        ink -= set(line) - {p for p in (line[0], line[-1]) if ends[p] > 1}


def kana_lines():
    face = freetype.Face(SOURCE + ".ttf")
    face.set_pixel_sizes(0, KANA_PPEM)
    return {chr(u): middle(face, chr(u)) for u in KANA}


# --- font ------------------------------------------------------------------

def build(job):
    style, kana = job
    font = TTFont(f"{SOURCE}{style}.ttf", recalcTimestamp=False)
    hints = {t: font[t] for t in ("fpgm", "prep", "cvt ") if t in font}
    drop_large_sizes(font)
    for tag, table in hints.items():
        font[tag] = table
    font["EBDT"]                                # load before sizes are added
    chars = {name: chr(u) for u, name in font.getBestCmap().items()}
    pen = LinePen(style, kana)
    for ppem in range(LARGEST_DRAWN + 1, LARGEST + 1):
        add_strike(font, pen, ppem, chars)
    old = font["name"].getDebugName(5).split()[-1]
    font["head"].fontRevision = float(VERSION)
    for rec in font["name"].names:
        text = rec.toUnicode()
        if rec.nameID == 10:
            text += LARGE_NOTICE + NOTICE
        else:
            text = text.replace(SOURCE, FAMILY).replace(SOURCE.replace(" ", ""), FAMILY.replace(" ", ""))
            if rec.nameID in (3, 5):
                text = text.replace(old, VERSION)
        rec.string = text
    save_both(font, f"{FAMILY}{style}.ttf")
    return style


if __name__ == "__main__":
    lines = kana_lines()
    with ProcessPoolExecutor() as pool:
        for done in pool.map(build, [(style, lines) for style in STYLES]):
            print("built " + FAMILY + done)
