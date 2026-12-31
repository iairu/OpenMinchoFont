#!/usr/bin/env python3
"""One-off: rename Open Mincho Mono Pixel 1.005 to Open Mincho Mono Crisp 1.006.

Only names and version change; bitmaps, outlines and metrics are untouched.
Usage: python3 tools/rename_crisp.py FONT.ttf ...   (also rewrites each .ttc)
"""
import sys

from fontTools.ttLib import TTFont

from kana import save_both

NOTICE = (" Changed again 2026-12-31 (version 1.006): renamed from Open Mincho Mono Pixel "
          "to Open Mincho Mono Crisp, no glyphs.")

for path in sys.argv[1:]:
    font = TTFont(path, recalcTimestamp=False)
    for n in font["name"].names:
        s = n.toUnicode()
        if n.nameID == 10:
            s += NOTICE
        else:
            s = s.replace("Open Mincho Mono Pixel", "Open Mincho Mono Crisp")
            s = s.replace("OpenMinchoMonoPixel", "OpenMinchoMonoCrisp").replace("1.005", "1.006")
        n.string = s
    font["head"].fontRevision = 1.006
    save_both(font, path)
