#!/usr/bin/env python3
"""One-off: rename Open Mincho Mono 1.001 to Open Mincho Mono Pixel 1.002.

Only names and version change; bitmaps, outlines and metrics are untouched.
Usage: rename_pixel.py IN.ttf OUT.ttf   (also writes OUT.ttc)
"""
import sys
from fontTools.ttLib import TTFont, TTCollection

NOTICE = " Changed again 2026-12-31 (version 1.002): renamed from Open Mincho Mono to Open Mincho Mono Pixel, no glyphs."

def main(src, dst):
    f = TTFont(src)
    for n in f["name"].names:
        s = n.toUnicode()
        if n.nameID in (1, 4):
            s = "Open Mincho Mono Pixel"
        elif n.nameID == 3:
            s = "OpenMinchoMonoPixel-1.002-2026"
        elif n.nameID == 5:
            s = "Version 1.002"
        elif n.nameID == 6:
            s = "OpenMinchoMonoPixel-Regular"
        elif n.nameID == 10:
            s = s.replace("Open Mincho Mono, assembled", "Open Mincho Mono Pixel, assembled", 1) + NOTICE
        n.string = s
    f["head"].fontRevision = 1.002
    f.save(dst)
    c = TTCollection()
    c.fonts = [TTFont(dst)]
    c.save(dst[:-4] + ".ttc")

main(*sys.argv[1:])
