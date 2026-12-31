#!/usr/bin/env python3
"""Check a finished font: characters, cells, pixels and joined Hindi letters.

Usage: check.py FONT.ttf TEXTFILE...   (needs fonttools, freetype-py, uharfbuzz)
Every character of the text files must be in the font.
"""
import sys

import freetype
import uharfbuzz as hb
from fontTools.ttLib import TTCollection, TTFont

import symbols


def wide(u):
    return 0x3000 <= u < 0xFB00 and not 0xD800 <= u < 0xF900 or 0xFF01 <= u < 0xFF61 or 0xFFE0 <= u < 0xFFE7


def main():
    path, problems = sys.argv[1], []
    font = TTFont(path)
    cmap = font.getBestCmap()
    text = set("".join(open(p, encoding="utf-8").read() for p in sys.argv[2:])) - set("\n\r\t")
    missing = sorted(c for c in text if ord(c) not in cmap and ord(c) < 0x1F000 and c not in "\u200b\u200c\u200d\ufe0f")
    if missing:
        problems.append("missing: " + "".join(missing))
    face = freetype.Face(path)
    crisp = "Crisp" in path or "Pixel" in path
    for ppem in [*range(10, 23), 24, 32, 48, 128]:
        face.set_pixel_sizes(0, ppem)
        cell = (ppem + 1) // 2
        bad, smooth = [], []
        for u in (cmap if ppem in (12, 17) else text | set(map(chr, symbols.ALL))):
            u = u if isinstance(u, int) else ord(u)
            if u not in cmap:
                continue
            face.load_char(chr(u), freetype.FT_LOAD_DEFAULT)
            g = face.glyph
            bitmap = g.format == freetype.FT_GLYPH_FORMAT_BITMAP
            if not 0x900 <= u < 0x980 and g.advance.x >> 6 != cell * (2 if wide(u) else 1):
                bad.append(chr(u))
            own = u < 0x900 or 0x1E00 <= u < 0x3000 or ppem <= 22 and (ppem > 10 or 0x900 <= u < 0x980)
            if not bitmap and own and (ppem <= 22 or crisp):
                smooth.append(chr(u))
        if bad:
            problems.append(f"{ppem} px: wrong width: {''.join(bad[:40])}")
        if smooth:
            problems.append(f"{ppem} px: no pixels: {''.join(smooth[:40])}")
    shaper = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    names = font.getGlyphOrder()
    for word, count in (("हिन्दी", 5), ("क्ष", 1), ("ज्ञ", 1), ("त्र", 1), ("द्ध", 1), ("र्म", 2), ("कि", 2), ("ट्र", 2)):
        buf = hb.Buffer()
        buf.add_str(word)
        buf.guess_segment_properties()
        hb.shape(shaper, buf)
        if len(buf.glyph_infos) != count or any(not i.codepoint for i in buf.glyph_infos):
            problems.append(f"{word}: {len(buf.glyph_infos)} glyphs")
    for language, zh in (("ja", False), ("zh-Hans", True), ("zh-Hant", True)):
        buf = hb.Buffer()
        buf.add_str("骨")
        buf.guess_segment_properties()
        buf.language = language
        hb.shape(shaper, buf)
        name = font.getGlyphName(buf.glyph_infos[0].codepoint)
        plain = font.getGlyphID(cmap[ord("骨")])
        if (buf.glyph_infos[0].codepoint != plain) != zh:
            problems.append(f"{language}: {name}")
    twin = TTCollection(path[:-4] + ".ttc").fonts
    if len(twin) != 1 or any(twin[0].reader[t] != font.reader[t] for t in font.reader.keys()):
        problems.append(".ttc differs from .ttf")
    o = font["OS/2"]
    if not all(o.ulCodePageRange1 >> b & 1 for b in (0, 1, 2, 4, 8, 17, 18, 19, 20)) or not font["post"].isFixedPitch:
        problems.append("OS/2 or post")
    print(path, len(cmap), "characters,", len(names), "glyphs:", "; ".join(problems) or "all good")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
