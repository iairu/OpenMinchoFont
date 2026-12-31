#!/usr/bin/env python3
"""Side-by-side picture of the smooth styles: MS Mincho (left), Open Mincho Mono (right).

MS Mincho has no bold or italic files, so the left side imitates the ones apps
create: bold repeats the text slightly to the right, italic slants it.
MS Mincho is only rendered to a picture here; you need your own copy.
Usage: compare_smooth_styles.py MSMINCHO.ttc OUT.png   (from the repository root, needs Pillow)
"""
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

ms, out = sys.argv[1:]
NEW = "Open Mincho Mono"
STYLES = ["", " Bold", " Italic", " Bold Italic"]
ROWS = [(16, "Kŕdeľ ďatľov učí koňa žrať kôru. C:\\dir {0} „Ahoj“ €50"),
        (24, "Kŕdeľ ďatľov učí koňa žrať. C:\\dir {0} €50"),
        (32, "Kŕdeľ ďatľov: C:\\dir {0} [1] €"), (48, "Kŕdeľ ďať C:\\a &5€"), (72, "Kŕdeľ Aag&5")]
W, F = 540, ImageFont.truetype


def imitated(px, text, bold, italic):
    h, base = int(px * 1.6), int(px * 1.2)
    im = Image.new("L", (W, h), 255)
    for dx in range(1 + (max(1, round(px / 24)) if bold else 0)):
        one = Image.new("L", (W, h), 255)
        ImageDraw.Draw(one).text((8 + dx, base), text, font=F(ms, px), fill=0, anchor="ls")
        im = ImageChops.darker(im, one)
    if italic:
        how = Image.Resampling.NEAREST if px < 23 else Image.Resampling.BICUBIC
        im = im.transform(im.size, Image.Transform.AFFINE, (1, .25, -.25 * base, 0, 1, 0), how, fillcolor=255)
    return im, base


H = 30 + sum(24 + 4 * int(px * 1.15) for px, _ in ROWS)
im = Image.new("L", (2 * W, H), 255)
d = ImageDraw.Draw(im)
d.text((8, 20), "Original MS Mincho, styles imitated", font=F(NEW + ".ttf", 16), fill=0, anchor="ls")
d.text((W + 8, 20), "Open Mincho Mono, real styles", font=F(NEW + ".ttf", 16), fill=0, anchor="ls")
y = 30
for px, text in ROWS:
    d.line((0, y, 2 * W, y), fill=190)
    d.text((8, y + 14), f"{px} px", font=F(NEW + ".ttf", 12), fill=120, anchor="ls")
    y += 16
    for s in STYLES:
        base = y + int(px * .92)
        left, b = imitated(px, text, "Bold" in s, "Italic" in s)
        box = (0, base - b)
        im.paste(ImageChops.darker(im.crop((*box, W, box[1] + left.height)), left), box)
        d.text((W + 8, base), text, font=F(NEW + s + ".ttf", px), fill=0, anchor="ls")
        y += int(px * 1.15)
    y += 8
d.line((W, 0, W, H), fill=190)
im.resize((4 * W, 2 * H), Image.Resampling.NEAREST).save(out, optimize=True)
