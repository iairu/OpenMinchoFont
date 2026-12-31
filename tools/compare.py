#!/usr/bin/env python3
"""Side-by-side picture: MS Mincho (left) and Open Mincho Mono (right).

MS Mincho is only rendered to a picture here; you need your own copy.
Usage: compare.py MSMINCHO.ttc "Left title" OUT.png
"""
import sys
from PIL import Image, ImageDraw, ImageFont

ms, title, out = sys.argv[1:]
NEW, UI = "Open Mincho Mono.ttf", "Open Mincho Mono.ttf"
SMALL = ["Quick fox: C:\\dir\\a ~/b {0} [1] \"x\"", "Kŕdeľ ďatľov učí koňa žrať kôru. „Ahoj“ €50"]
ROWS = [(12, SMALL), (16, SMALL), (20, SMALL), (22, SMALL),
        (24, [SMALL[0], SMALL[1][:-4]]), (32, ["Kŕdeľ ďatľov učí koňa žrať", "C:\\dir {0} [1] #5 €20"]),
        (48, ["Kŕdeľ ďatľov učí", "AaGgQq 0123 C:\\a"]),
        (72, ["Kŕdeľ ďať", "Aa&g 0123"]), (96, ["Kŕdeľ"])]
W = 520
H = 34 + sum(26 + sum(int(p * 1.12) + 2 for _ in t) for p, t in ROWS)
im = Image.new("L", (2 * W, H), 255)
d = ImageDraw.Draw(im)
lab = ImageFont.truetype(UI, 16)
d.text((8, 8), title, font=lab, fill=0)
d.text((W + 8, 8), "Open Mincho Mono", font=lab, fill=0)
y = 30
for px, lines in ROWS:
    d.line((0, y, 2 * W, y), fill=190)
    d.text((8, y + 4), f"{px} px", font=ImageFont.truetype(UI, 12), fill=120)
    y += 20
    for t in lines:
        for x, f in ((0, ms), (W, NEW)):
            d.text((x + 8, y + int(px * .9)), t, font=ImageFont.truetype(f, px), fill=0, anchor="ls")
        y += int(px * 1.12) + 2
    y += 6
d.line((W, 0, W, H), fill=190)
im.resize((4 * W, 2 * H), Image.NEAREST).save(out, optimize=True)
