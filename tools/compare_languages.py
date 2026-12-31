#!/usr/bin/env python3
"""Three pictures of text in many languages.

comparison-languages.png    the original MS Mincho and Open Mincho Mono at the same sizes
comparison-all-styles.png   the original MS Mincho and all twelve fonts at 16 and 32 px
comparison-pixel-languages.png  the original MS Mincho and Pixel, regular and bold, above 22 px

A character that a font does not have shows as a grey box. Every pixel is doubled.
MS Mincho is only rendered to a picture here; you need your own copy.
Usage: compare_languages.py MSMINCHO.ttc   (needs Pillow, freetype-py, uharfbuzz)
"""
import os
import sys

import freetype
import uharfbuzz as hb
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE = ["if (a[0] != O1l && b <= ~c) { x = \"C:\\\\dir\\n\"; }",
        "s = `${i | 1}` + 'it' ?? /^\\w+[^\\\\]*$/; #tag @user",
        "{[()]} <> 0Oo 1lI| \\/ '\"` .,:; ~- _ ^ * + = & % $"]
TEXT = ["Kŕdeľ ďatľov · Žluťoučký kůň · Zażółć gęślą jaźń",
        "Őrült tűz · Știință, țară · Größe, Übung · Smörgåsbord",
        "Één coördinaat · Garçon, cœur, où · Perché, città",
        "¿Señor? ¡Año! · São, ação · Işık, İğne, şoför",
        "Tiếng Việt, Nguyễn · Selamat pagi",
        "Съешь ещё, ёж · Їжак, ґанок, є · नमस्ते हिन्दी",
        "日本語 ひらがな カタカナ · 한국어 · 简体中文 · 繁體中文"]


class Face:
    def __init__(self, path):
        self.path, self.ft = path, freetype.Face(path)
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def draw(self, im, px, text, x, base):
        self.ft.set_pixel_sizes(0, px)
        runs = []
        for char in text:                       # Devanagari has to be shaped on its own
            hindi = 0x900 <= ord(char) < 0x980
            if runs and runs[-1][0] == hindi:
                runs[-1][1] += char
            else:
                runs.append([hindi, char])
        for hindi, run in runs:
            buf = hb.Buffer()
            known = [c if hindi or self.ft.get_char_index(c) else "\uffff" for c in run]
            buf.add_str("".join(known))         # no accents put together from pieces
            buf.guess_segment_properties()
            hb.shape(self.hb, buf)
            for info in buf.glyph_infos:
                if not info.codepoint:
                    wide = px if ord(run[info.cluster]) > 0x2E80 else (px + 1) // 2
                    ImageDraw.Draw(im).rectangle((x + 1, base - px * 3 // 4, x + wide - 2, base), outline=190)
                    x += wide
                    continue
                self.ft.load_glyph(info.codepoint, freetype.FT_LOAD_RENDER)
                g, b = self.ft.glyph, self.ft.glyph.bitmap
                mono, data = b.pixel_mode == freetype.FT_PIXEL_MODE_MONO, bytes(b.buffer)
                for r in range(b.rows):
                    for c in range(b.width):
                        a = ((data[r * b.pitch + c // 8] >> (7 - c % 8) & 1) * 255 if mono
                             else data[r * b.pitch + c])
                        at = x + g.bitmap_left + c, base - g.bitmap_top + r
                        if a and 0 <= at[0] < im.width and 0 <= at[1] < im.height:
                            im.putpixel(at, im.getpixel(at) * (255 - a) // 255)
                x += g.advance.x >> 6
        return x


def sheet(blocks, width):
    """blocks: rows of [(face, size, lines, label)], side by side in each row."""
    step = lambda px: round(px * 1.25) + 2
    label = Face(os.path.join(ROOT, "Open Mincho Mono.ttf"))
    heights = [max(26 + len(lines) * step(px) for _, px, lines, _ in row) for row in blocks]
    im = Image.new("L", (width, sum(heights)), 255)
    y = 0
    for row, height in zip(blocks, heights):
        column = width // len(row)
        ImageDraw.Draw(im).line((0, y, width, y), fill=190)
        for i, (face, px, lines, name) in enumerate(row):
            label.draw(im, 12, name, i * column + 8, y + 15)
            for n, text in enumerate(lines):
                end = face.draw(im, px, text, i * column + 8, y + 22 + n * step(px) + round(px * .95))
                assert end <= (i + 1) * column, (text, px, end - i * column)
            if i:
                ImageDraw.Draw(im).line((i * column, y, i * column, y + height), fill=190)
        y += height
    return im.resize((2 * im.width, 2 * im.height), Image.NEAREST)


def main():
    ms, mono = Face(sys.argv[1]), Face(os.path.join(ROOT, "Open Mincho Mono.ttf"))
    rows = [[(f, px, lines, f"{name}, {px} px") for f, name in ((ms, "Original MS Mincho"), (mono, "Open Mincho Mono"))]
            for px, lines in ((12, CODE + TEXT), (16, CODE + TEXT), (20, CODE[1:2] + TEXT[4:]))]
    short = ["Šťava Żółć Tiếng Việt", "Съешь ещё Їжак ґанок", "नमस्ते हिन्दी · 한국어", "日本語 ひらがな 简体中文"]
    rows.append([(f, 32, short, f"{name}, 32 px") for f, name in ((ms, "Original MS Mincho"), (mono, "Open Mincho Mono"))])
    sheet(rows, 1300).save(os.path.join(ROOT, "comparison-languages.png"), optimize=True)

    rows = []
    for style in ("", " Bold", " Italic", " Bold Italic"):
        for px, lines in ((16, ["Šťava Żółć Tiếng Việt → ≠ ₹", "Съешь ещё Їжак नमस्ते हिन्दी", "日本語 ひらがな 한국어 繁體中文"]),
                          (32, ["Żółć Việt Їжак", "नमस्ते 한국어 →", "日本語 简体中文"])):
            # MS Mincho exists in one style only, so it is shown once, and never slanted or thickened.
            original = (ms, px, lines, f"Original MS Mincho, {px} px") if not style else (
                ms, px, [], f"Original MS Mincho has no{style.lower()}")
            rows.append([original] + [(Face(os.path.join(ROOT, f"Open Mincho Mono{family}{style}.ttf")), px, lines,
                                       f"{family.strip() or 'Open Mincho Mono'}{style}, {px} px")
                                      for family in ("", " Crisp", " Pixel")])
    sheet(rows, 1280).save(os.path.join(ROOT, "comparison-all-styles.png"), optimize=True)

    few = ["Šťava Żółć Việt", "Їжак नमस्ते हिन्दी", "日本語 ひらがな 한국어", "简体中文 繁體中文"]
    pixel = [Face(os.path.join(ROOT, f"Open Mincho Mono Pixel{style}.ttf")) for style in ("", " Bold")]
    rows = [[(f, px, lines, f"{name}, {px} px") for f, name in
             ((ms, "Original MS Mincho"), (pixel[0], "Pixel"), (pixel[1], "Pixel Bold"))]
            for px, lines in ((24, few), (27, few), (37, ["Żółć ґанок", "नमस्ते हिन्दी 한국어", "日本語 简体 ひら"]),
                              (64, ["Žltý हिन्दी", "한국 日本"]))]
    sheet(rows, 1200).save(os.path.join(ROOT, "comparison-pixel-languages.png"), optimize=True)


if __name__ == "__main__":
    main()
