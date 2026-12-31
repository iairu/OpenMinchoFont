"""One-pixel strokes for Chinese characters, Hangul and East Asian marks.

The Pixel fonts draw every stroke one pixel wide (two in bold). For some 39,000
characters, storing the pixels of every size up to 128 px would take gigabytes, so:
  - DRAWN sizes are stored as pixels
  - for all other sizes the outline is a set of thin bars along the middle of the
    strokes, and TrueType instructions make each bar exactly one pixel wide on the
    pixel grid, whatever the size.
The middle lines are found in the outlines of the open fonts. No MS Mincho data.
"""
import struct

import freetype
import numpy as np

import build_one_pixel
from build_one_pixel import chains, curve, middle, simpler, walk

PPEM = build_one_pixel.KANA_PPEM                # size at which the middle is found
UNIT = 2048 / PPEM
HALF, BOLD = 32, 56                                 # half the width of a bar, in font units
FUNCTIONS = 4                                   # how many are added to the font program
LARGEST = 128                                   # instructions stop here, like the pixels of the letters


def straight(lines):
    """Make nearly level or upright strokes exactly so, and drop needless points."""
    points = sorted({p for line in lines for p in line})
    for axis in (1, 0):
        parent = {p: p for p in points}

        def root(p):
            while parent[p] != p:
                parent[p] = parent[parent[p]]
                p = parent[p]
            return p
        for line in lines:
            for a, b in zip(line, line[1:]):
                off, along = abs(a[axis] - b[axis]), abs(a[1 - axis] - b[1 - axis])
                if off <= 1 and along >= 2 or off <= 4 and along >= 12 * off:
                    parent[root(a)] = root(b)
        sums = {}
        for line in lines:                      # long strokes count for more
            for a, b in zip(line, line[1:]):
                n = abs(a[1 - axis] - b[1 - axis]) + .01
                s = sums.setdefault(root(a), [0, 0]) if root(a) == root(b) else None
                if s:
                    s[0] += n * (a[axis] + b[axis]) / 2
                    s[1] += n
        moved = {}
        for p in points:
            s = sums.get(root(p))
            v = s[0] / s[1] if s else p[axis]
            if abs(v - p[axis]) > 5:            # a chain of small steps is a slope after all
                v = p[axis]
            moved[p] = (v, p[1]) if axis == 0 else (p[0], v)
        lines = [[moved[p] for p in line] for line in lines]
        points = sorted({p for line in lines for p in line})
    out = []
    for line in lines:
        kept = [line[0]]
        for p, q in zip(line[1:], line[2:] + [None]):
            if p == kept[-1]:
                continue
            a = kept[-1]
            if q and (a[0] == p[0] == q[0] or a[1] == p[1] == q[1]) and (
                    (p[0] - a[0]) * (q[0] - p[0]) + (p[1] - a[1]) * (q[1] - p[1]) > 0):
                continue
            kept.append(p)
        if len(kept) > 1:
            out.append(kept)
    return out


SOLID = "【】〓"                                # shown by their edge
DOT = [[(-16, y), (16, y)] for y in (-16, 0, 16)]


def shapes(face, char):
    """The separate parts of a character as sets of pixels at the working size."""
    face.load_char(char, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_MONO
                   | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_NO_HINTING)
    slot, b = face.glyph, face.glyph.bitmap
    if not b.rows:
        return []
    bits = np.unpackbits(np.frombuffer(bytes(b.buffer), np.uint8).reshape(b.rows, b.pitch), axis=1)[:, :b.width]
    rest = {(int(x) + slot.bitmap_left, slot.bitmap_top - 1 - int(y)) for y, x in zip(*np.nonzero(bits))}
    out = []
    while rest:
        part = todo = {rest.pop()}
        while todo:
            todo = {(x + i, y + j) for x, y in todo for i in (-1, 0, 1) for j in (-1, 0, 1)} & rest
            rest -= todo
            part = part | todo
        out.append(part)
    return out


def lines(face, char):
    """Middle lines of a character of an outline font, in units of 2048 per em."""
    face.set_pixel_sizes(0, PPEM)
    scale = lambda x, y: ((x + .5) * UNIT, (y + .5) * UNIT)
    if char in SOLID:
        found = [simpler(line) for part in shapes(face, char)
                 for line in chains({(x, y) for x, y in part
                                     if not {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)} <= part})]
        return [[scale(*p) for p in line] for line in straight(found)]
    found = middle(face, char)
    dots = []
    if not 0x3100 <= ord(char) < 0xFF00 or char == "ㆍ":        # full stops and the like are dots, not strokes
        for part in shapes(face, char):
            (x0, y0), (x1, y1) = np.min(list(part), 0), np.max(list(part), 0)
            w, h = x1 - x0 + 1, y1 - y0 + 1
            if max(w, h) < PPEM * .2 and max(w, h) < 1.4 * min(w, h) and len(part) > .7 * w * h:
                found = [line for line in found if line[0] not in part]
                x, y = scale((x0 + x1) / 2, (y0 + y1) / 2)
                dots += [[(x + i, y + j) for i, j in line] for line in DOT]
    return [[scale(*p) for p in line] for line in straight(found)] + dots


def bars(drawing, half=HALF):
    """A bar for each piece of a line, as four corners in the order that the instructions expect."""
    out = []
    for line in drawing:
        for a, b in zip(line, line[1:]):
            if abs(a[0] - b[0]) >= abs(a[1] - b[1]):
                (x0, y0), (x1, y1) = sorted((a, b))
                quad = (x0 - half, y0 + half), (x1 + half, y1 + half), (x1 + half, y1 - half), (x0 - half, y0 - half)
            else:
                (x0, y0), (x1, y1) = sorted((a, b), key=lambda p: p[1])
                quad = (x1 - half, y1 + half), (x1 + half, y1 + half), (x0 + half, y0 - half), (x0 - half, y0 - half)
            out.append(tuple((round(x), round(y)) for x, y in quad))
    return out


def pixels(drawing, ppem, cell, bold):
    """Pixels (x, y up from the baseline) that the instructions would give."""
    s, ink = ppem / 2048, set()
    top = 2 if bold else 1
    for line in drawing:
        at = [(min(max(int(x * s // 1), 0), cell - top), min(int(y * s // 1), round(.875 * ppem) - top)) for x, y in line]
        for a, b in zip(at, at[1:]):
            ink |= set(walk(curve(a, "-", b))) if a != b else {a}
    if bold:
        ink = {(x + i, y + j) for x, y in ink for i in (0, 1) for j in (0, 1)}
    return ink


def picture(drawing, ppem, cell, bold):
    """The same pixels as an array of one em high."""
    im = np.zeros((ppem, cell), bool)
    ascent = round(.875 * ppem)
    for x, y in pixels(drawing, ppem, cell, bold):
        if 0 <= x < cell and 0 <= ascent - 1 - y < ppem:
            im[ascent - 1 - y, x] = True
    return im


# --- instructions -------------------------------------------------------------

def tables(fpgm, prep, cvt, functions, bold):
    """The font's programs with the bar functions added; returns them and the first new function.

    Corners are numbered 0 left top, 1 right top, 2 right bottom, 3 left bottom. The middle of the
    stroke is HALF inwards. Left and bottom edges go to the edge of the pixel that the middle is
    in, right and top edges one pixel (two in bold) further.
    """
    low, high, quad, main = range(functions, functions + 4)
    index = len(cvt) // 2
    wide = 128 if bold else 64
    push = lambda *v: bytes([0xB0 + len(v) - 1, *v]) if max(v) < 256 else (
        bytes([0xB8 + len(v) - 1]) + struct.pack(f">{len(v)}h", *v))
    DUP, POP, SWAP, CALL, ENDF, FDEF = b"\x20", b"\x21", b"\x23", b"\x2B", b"\x2D", b"\x2C"
    ADD, SUB, FLOOR, GC, SCFS, RCVT = b"\x60", b"\x61", b"\x66", b"\x46", b"\x48", b"\x45"
    AXIS_X, AXIS_Y, LOOPCALL, MPPEM, GT = b"\x01", b"\x00", b"\x2A", b"\x4B", b"\x52"
    IF, ELSE, EIF, INSTCTRL = b"\x58", b"\x1B", b"\x59", b"\x8E"

    def corner(offset, function):               # leaves the first corner's number on the stack
        return DUP + (push(offset) + ADD if offset else b"") + push(function) + CALL
    # ADD works on 26.6 numbers and on whole ones alike.
    code = push(low) + FDEF + DUP + GC + push(index) + RCVT + ADD + FLOOR + SCFS + ENDF
    code += push(high) + FDEF + DUP + GC + push(index) + RCVT + SUB + FLOOR + push(wide) + ADD + SCFS + ENDF
    code += (push(quad) + FDEF
             + AXIS_X + corner(0, low) + corner(1, high) + corner(2, high) + corner(3, low)
             + AXIS_Y + corner(0, high) + corner(1, high) + corner(2, low) + corner(3, low)
             + push(4) + ADD + ENDF)
    code += (push(main) + FDEF + MPPEM + push(LARGEST) + GT + IF + POP + ELSE
             + push(0) + SWAP + push(quad) + LOOPCALL + POP + EIF + ENDF)
    native = push(4, 3) + INSTCTRL              # let instructions work sideways under ClearType too
    return fpgm + code, prep + native, cvt + struct.pack(">h", BOLD if bold else HALF), main


def program(count, main):
    if count < 256 and main < 256:
        return bytes([0xB1, count, main, 0x2B])
    return b"\xB9" + struct.pack(">hh", count, main) + b"\x2B"


def glyph(drawing, main, bold):
    """Glyph bytes and left side bearing."""
    quads = bars(drawing, BOLD if bold else HALF)
    if not quads:
        return b"", 0
    pts = np.array(quads).reshape(-1, 2)
    n = len(quads)
    code = program(n, main)
    x0, y0 = pts.min(0)
    x1, y1 = pts.max(0)
    data = struct.pack(">hhhhh", n, x0, y0, x1, y1) + (np.arange(1, n + 1) * 4 - 1).astype(">u2").tobytes()
    data += struct.pack(">H", len(code)) + code
    flags, coords = [], []
    parts = []
    for axis, (short, same) in enumerate(((2, 16), (4, 32))):
        d = np.diff(pts[:, axis], prepend=0)
        flag, out = np.ones(len(d), int) * (axis == 0), bytearray()
        for i, v in enumerate(d.tolist()):
            if v == 0:
                flag[i] |= same
            elif -256 < v < 256:
                flag[i] |= short | (same if v > 0 else 0)
                out.append(abs(v))
            else:
                out += struct.pack(">h", v)
        flags.append(flag)
        coords.append(bytes(out))
    both = (flags[0] | flags[1]).tolist()
    both[0] |= 64                               # the bars overlap
    packed, i = bytearray(), 0
    while i < len(both):
        j = i
        while j + 1 < len(both) and both[j + 1] == both[i] and j - i < 255:
            j += 1
        packed += bytes([both[i]]) if j == i else bytes([both[i] | 8, j - i])
        i = j + 1
    data += bytes(packed) + coords[0] + coords[1]
    data += b"\0" * (-len(data) % 4)
    return data, int(x0)
