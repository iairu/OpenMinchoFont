"""Pixel sources of the two-cell scripts: Chinese characters, Hangul and East Asian marks.

Every size is a square picture, N x N pixels, as a numpy array. Hand-drawn pixels are
used where a free font has them; the rest is drawn from the outlines, fitted to the
pixel grid by FreeType. No MS Mincho data.
"""
import ctypes
import os

import freetype
import numpy as np
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "derivedFrom")
UMING = os.path.join(SRC, "uming", "uming.ttc")
HANAZONO = os.path.join(SRC, "hanazono", "HanaMinA.ttf")
BATANG = os.path.join(SRC, "baekmuk", "batang.ttf")
CN, TW = 0, 2                                   # faces of UMing: mainland and Taiwanese shapes
HEAVIER = (56, 14)                              # bold: units added to upright and level strokes
SIZES = (12, 14, 16, 18, 20)
JAPANESE = {12: "shinonome/shnmk12min.bdf", 14: "shinonome/shnmk14min.bdf", 16: "shinonome/shnmk16min.bdf",
            18: "ayu/k18m.bdf", 20: "kappa20/k20m.bdf"}
KOREAN = {n: f"baekmuk/batang{n}.bdf" for n in SIZES}


def bdf(path, size, encoding):
    """{character: picture} of an EUC font, its cell centred in the square."""
    out, rows = {}, None
    with open(os.path.join(SRC, path), encoding="latin-1") as fh:
        for line in fh:
            w = line.split()
            if not w:
                continue
            if w[0] == "FONT_ASCENT":
                asc = int(w[1])
            elif w[0] == "FONT_DESCENT":
                desc = int(w[1])
            elif w[0] == "ENCODING":
                code = int(w[1])
            elif w[0] == "BBX":
                bw, bh, bx, by = map(int, w[1:])
            elif w[0] == "BITMAP":
                rows = []
            elif w[0] == "ENDCHAR":
                try:
                    ch = bytes([code >> 8 | 0x80, code & 0xFF | 0x80]).decode(encoding)
                except (UnicodeDecodeError, ValueError):
                    ch = None
                if ch and rows:
                    ink = np.array([[int(r, 16) >> (len(r) * 4 - 1 - x) & 1 for x in range(bw)] for r in rows], bool)
                    out[ch] = placed(ink, bx, asc - by - bh - (asc + desc - size) // 2, size)
                rows = None
            elif rows is not None:
                rows.append(w[0])
    return out


def bolder(im):
    """Thicken upright strokes by a pixel where that leaves a gap to the next stroke."""
    right = np.zeros_like(im)
    right[:, 1:] = im[:, :-1]
    after = np.zeros_like(im)
    after[:, :-1] = im[:, 1:]
    return im | (right & ~after)


def placed(ink, left, top, size):
    """Put ink into the square, moved inside if it sticks out by a pixel or two."""
    out = np.zeros((size, size), bool)
    ys, xs = np.nonzero(ink)
    if not len(ys):
        return out
    ink = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    left, top = left + xs.min(), top + ys.min()
    h, w = ink.shape
    if h > size or w > size:                    # a few symbols are larger than the cell
        ink = ink[:size, :size]
        h, w = ink.shape
    left, top = min(max(left, 0), size - w), min(max(top, 0), size - h)
    out[top:top + h, left:left + w] = ink
    return out


class Outlines:
    """Characters of an outline font as pictures: its own bitmaps, or fitted outlines."""

    def __init__(self, path, index=0, own=False):
        self.face, self.own = freetype.Face(path, index), own

    def picture(self, ch, size):
        self.face.set_pixel_sizes(0, size)
        flags = freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_MONO
        slot = self.face.glyph
        if self.own:
            self.face.load_char(ch, flags)
        if not self.own or slot.format != freetype.FT_GLYPH_FORMAT_BITMAP or not self.face.available_sizes or size > 16:
            self.face.load_char(ch, flags | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_FORCE_AUTOHINT)
        b = slot.bitmap
        if not b.rows:
            return np.zeros((size, size), bool)
        ink = np.unpackbits(np.frombuffer(bytes(b.buffer), np.uint8).reshape(b.rows, b.pitch), axis=1)[:, :b.width]
        return placed(ink.astype(bool)[:size, :size], slot.bitmap_left, round(size * .875) - slot.bitmap_top, size)


class Tracer:
    """Glyphs of another font, scaled to 2048 units per em and made bolder on request."""

    def __init__(self, path, index=0):
        self.face = freetype.Face(path, index)
        self.scale = 2048 / self.face.units_per_EM

    def has(self, u):
        return bool(self.face.get_char_index(u))

    def glyph(self, u, bold, dx=0, sx=1.0):
        self.face.load_char(chr(u), freetype.FT_LOAD_NO_SCALE | freetype.FT_LOAD_NO_BITMAP)
        o = self.face.glyph.outline
        raw = ctypes.byref(o._FT_Outline)
        if not o.contours:
            return b"", 0
        k = 16 * self.scale
        m = freetype.FT_Matrix(int(k * sx * 65536), 0, 0, int(k * 65536))
        freetype.FT_Outline_Transform(raw, ctypes.byref(m))
        if bold:
            freetype.FT_Outline_EmboldenXY(raw, HEAVIER[0] * 16, HEAVIER[1] * 16)
        pts = np.array(o.points, float) / 16
        if bold:
            pts -= np.array(HEAVIER) / 2
        pts = np.rint(pts + (dx, 0)).astype(int)
        return compiled(pts, [t & 1 for t in o.tags], list(o.contours))


def compiled(points, on, ends):
    g = Glyph()
    g.numberOfContours = len(ends)
    g.coordinates = GlyphCoordinates([tuple(map(int, p)) for p in points])
    g.flags = bytearray(on)
    g.endPtsOfContours = ends
    g.program = Program()
    g.program.fromBytecode(b"")
    g.recalcBounds(None)
    data = g.compile(None, recalcBBoxes=False)
    data += b"\0" * (-len(data) % 4)
    return data, g.xMin
