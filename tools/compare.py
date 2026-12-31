#!/usr/bin/env python3
"""The README picture: MS Mincho and the three Open Mincho Mono fonts, regular style.

Each font is drawn the way it asks to be: with its own pixel sizes where it has
them, and with smoothed outlines elsewhere. Every pixel is then doubled, so that
showing the picture at half its size (1104 wide) is exact on normal and on
high-resolution screens.
MS Mincho is only rendered to a picture here; you need your own copy.
Usage: compare.py MSMINCHO.ttc OUT.png   (needs Pillow, freetype-py)
"""
import os
import sys

import freetype
from PIL import Image, ImageDraw

ms, out = sys.argv[1:]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MONO = os.path.join(ROOT, "Open Mincho Mono.ttf")
CRISP = os.path.join(ROOT, "Open Mincho Mono Crisp.ttf")
PIXEL = os.path.join(ROOT, "Open Mincho Mono Pixel.ttf")
FONTS = [("Original MS Mincho", ms), ("Open Mincho Mono", MONO), ("Open Mincho Mono Crisp", CRISP),
         ("Open Mincho Mono Pixel", PIXEL)]
SMALL = ["Quick brown fox jumps", "Kŕdeľ ďatľov učí koňa", "C:\\dir {0} [1] „A“ €5"]
ROWS = [(px, SMALL) for px in (11, 12, 14, 16, 18, 20, 22)] + [
    (24, SMALL[:2] + ["C:\\dir {0} [1] „A“"]),
    (32, ["Quick brown fox", "Kŕdeľ ďatľov učí", "C:\\dir {0} [1]"]),
    (48, ["Quick fox", "Kŕdeľ ďať", "C:\\a {0}"])]
W, PAD = 276, 8                                 # column width, left margin


def draw(im, path, px, text, x, base, end, ink=0):
    """Draw text and return the characters that did not come from the font's bitmaps."""
    face = freetype.Face(path)
    face.set_pixel_sizes(0, px)
    smooth = set()
    for char in text:
        face.load_char(char, freetype.FT_LOAD_RENDER)
        g, b = face.glyph, face.glyph.bitmap
        mono = b.pixel_mode == freetype.FT_PIXEL_MODE_MONO
        if b.rows and not mono:
            smooth.add(char)
        data = bytes(b.buffer)
        for r in range(b.rows):
            for c in range(b.width):
                a = (data[r * b.pitch + c // 8] >> (7 - c % 8) & 1) * 255 if mono else data[r * b.pitch + c]
                if a:
                    at = x + g.bitmap_left + c, base - g.bitmap_top + r
                    im.putpixel(at, im.getpixel(at) + (ink - im.getpixel(at)) * a // 255)
        x += g.advance.x >> 6
    assert x <= end, f"{text!r} is too wide at {px} px"
    return smooth


def step(px):
    return round(px * 1.15) + 2


height = 30 + sum(26 + len(lines) * step(px) for px, lines in ROWS)
im = Image.new("L", (len(FONTS) * W, height), 255)
d = ImageDraw.Draw(im)
for i, (name, _) in enumerate(FONTS):
    draw(im, PIXEL, 16, name, i * W + PAD, 20, (i + 1) * W)
y = 30
for px, lines in ROWS:
    d.line((0, y, len(FONTS) * W, y), fill=190)
    draw(im, PIXEL, 12, f"{px} px", PAD, y + 14, W, 120)
    y += 20
    for text in lines:
        for i, (name, path) in enumerate(FONTS):
            smooth = draw(im, path, px, text, i * W + PAD, y + round(px * .9), (i + 1) * W)
            if px <= 22 or path in (CRISP, PIXEL):       # MS Mincho has no pixel version of the euro sign
                assert smooth <= ({"€"} if path == ms else set()), f"{name}, {px} px: smooth {smooth}"
            else:
                assert smooth == set(text) - {" "}, f"{name}, {px} px: not smooth"
        y += step(px)
    y += 6
for i in range(1, len(FONTS)):
    d.line((i * W, 0, i * W, height), fill=190)
im.resize((2 * im.width, 2 * height), Image.NEAREST).save(out, optimize=True)
