#!/usr/bin/env python3
"""Side-by-side picture of the styles: MS Mincho (left), Open Mincho Mono Pixel (right).

MS Mincho has no bold or italic files, so apps fake them. The left side imitates
that: bold draws the text twice, one pixel apart, and italic slants it.
MS Mincho is only rendered to a picture here; you need your own copy.
Usage: compare_styles.py MSMINCHO.ttc "Left title" OUT.png   (needs Pillow, freetype-py)
"""
import os
import sys

import freetype
from PIL import Image, ImageDraw

ms, title, out = sys.argv[1:]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW = os.path.join(ROOT, "Open Mincho Mono Pixel")
STYLES = ["", " Bold", " Italic", " Bold Italic"]
SIZES = [11, 12, 14, 16, 18, 20, 22]
TEXT = "Kŕdeľ ďatľov: C:\\dir {0} [1] „Ahoj“ €50"
W = 490
MONO = freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_MONO


def draw(im, path, px, text, x, base, bold=False, italic=False, ink=0):
    face = freetype.Face(path)
    face.set_pixel_sizes(0, px)
    for char in text:
        face.load_char(char, MONO)
        g, b = face.glyph, face.glyph.bitmap
        for r in range(b.rows):
            up = g.bitmap_top - r
            for c in range(b.width):
                if b.buffer[r * b.pitch + c // 8] >> (7 - c % 8) & 1:
                    for extra in range(1 + bold):
                        im.putpixel((x + g.bitmap_left + c + extra + (up // 3 if italic else 0),
                                     base - up), ink)
        x += g.advance.x >> 6
    return x


rows = [(px, s) for px in SIZES for s in STYLES]
height = 30 + sum(px + 5 for px, _ in rows) + 24 * len(SIZES)
im = Image.new("L", (2 * W, height), 255)
d = ImageDraw.Draw(im)
draw(im, NEW + ".ttf", 16, title, 8, 20)
draw(im, NEW + ".ttf", 16, "Open Mincho Mono Pixel, real styles", W + 8, 20)
y = 30
for px in SIZES:
    d.line((0, y, 2 * W, y), fill=190)
    draw(im, NEW + ".ttf", 12, f"{px} px", 8, y + 14, ink=120)
    y += 18
    for s in STYLES:
        y += px + 5
        draw(im, ms, px, TEXT, 8, y - 4, "Bold" in s, "Italic" in s)
        draw(im, NEW + s + ".ttf", px, TEXT, W + 8, y - 4)
    y += 6
d.line((W, 0, W, height), fill=190)
im.resize((4 * W, 2 * height), Image.NEAREST).save(out, optimize=True)
