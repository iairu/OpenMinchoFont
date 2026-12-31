#!/usr/bin/env python3
"""Side-by-side picture above 22 px: MS Mincho (left), Open Mincho Mono Crisp or Pixel (right).

Both are drawn without smoothing, one image pixel per screen pixel. MS Mincho is
only rendered to a picture here; you need your own copy. Its bold and italic are
left out, because it has none.
Usage: compare_large_pixels.py MSMINCHO.ttc "Open Mincho Mono Crisp" OUT.png   (from the repository root)
Needs: freetype-py pillow
"""
import sys

import freetype
from PIL import Image, ImageDraw

ms, NEW, out = sys.argv[1:]
SIZES = [16, 24, 32, 48, 64, 80, 96]            # 12 to 72 pt in the Windows font viewer
TEXT = "Kŕdeľ ďatľov učí koňa žrať kôru. (1) [2] {3}"
STYLES = [" Bold", " Italic", " Bold Italic"]
W, FLAGS = 760, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_MONO


def draw(im, path, px, text, x, base, end, ink=0):
    face = freetype.Face(path)
    face.set_pixel_sizes(0, px)
    for char in text:
        face.load_char(char, FLAGS)
        g, b = face.glyph, face.glyph.bitmap
        if x + (g.advance.x >> 6) > end:
            break
        data = bytes(b.buffer)
        for r in range(b.rows):
            for c in range(b.width):
                if data[r * b.pitch + c // 8] >> (7 - c % 8) & 1:
                    im.putpixel((x + g.bitmap_left + c, base - g.bitmap_top + r), ink)
        x += g.advance.x >> 6


rows = [(px, "") for px in SIZES] + [(px, s) for s in STYLES for px in (24, 48)]
im = Image.new("L", (2 * W, 34 + sum(int(px * 1.15) + 22 for px, _ in rows)), 255)
d = ImageDraw.Draw(im)
draw(im, NEW + ".ttf", 16, "MS Mincho", 8, 22, W)
draw(im, NEW + ".ttf", 16, NEW, W + 8, 22, 2 * W)
y = 34
for px, style in rows:
    d.line((0, y, 2 * W, y), fill=200)
    draw(im, NEW + ".ttf", 12, f"{px} px{style}", 8, y + 13, W, 120)
    y += 18
    if not style:
        draw(im, ms, px, TEXT, 8, y + int(px * .92), W - 4)
    draw(im, NEW + style + ".ttf", px, TEXT, W + 8, y + int(px * .92), 2 * W - 4)
    y += int(px * 1.15) + 4
d.line((W, 0, W, im.height), fill=200)
im.save(out, optimize=True)
