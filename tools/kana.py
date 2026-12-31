"""Add kana to a finished Open Mincho font, so that Windows shows its pixel sizes.

DirectWrite, the text renderer of most current Windows apps, uses the bitmaps in
a font only if the font looks East Asian: it needs a CJK code page in OS/2 (these
fonts already have JIS) and glyphs for the six hiragana in REQUIRED. Six letters
alone would look broken in Japanese text, so this adds the whole kana set.

Sources, all in derivedFrom: UMing (outlines and 11-16 px), Ayu 18 (18 px) and
Kappa 20 (20 px). Other sizes centre the next smaller one. No MS Mincho data.
See http://www.electronicdissonance.com/2010/01/raster-fonts-in-visual-studio-2010.html

Usage: from kana import add_kana; add_kana(font) as the last step before saving,
or: python3 tools/kana.py FONT.ttf   (updates the .ttf and .ttc in place)
"""
import copy
import os
import sys

import numpy as np
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTCollection, TTFont
from fontTools.ttLib.tables.E_B_D_T_ import ebdt_bitmap_format_5
from fontTools.ttLib.tables._g_l_y_f import Glyph
from PIL import Image, ImageDraw, ImageFont

from wide_sources import Tracer, bolder

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "derivedFrom")
UMING = os.path.join(SRC, "uming", "uming.ttc")
REQUIRED = [0x3044, 0x3046, 0x304B, 0x3057, 0x306E, 0x3093]
KANA = ([0x3000, 0x3001, 0x3002, 0x300C, 0x300D] + list(range(0x3041, 0x3094))
        + list(range(0x309B, 0x309F)) + list(range(0x30A1, 0x30F7)) + list(range(0x30FB, 0x30FF)))
WIDE = 2048                                     # two cells
NOTICE = (" Kana added 2026-12-31 from UMing (outlines, 11-17 px), Ayu 18 (18-19 px) and "
          "Kappa 20 (20-22 px), so that Windows uses the pixel sizes.")

LARGEST_DRAWN = 22      # larger bitmaps are added last, by build_large_pixels.py
LARGE_NOTICE = (" Sizes above 22 px redrawn 2026-12-31 (version 1.005): outlines replaced by those of "
                "the matching Open Mincho Mono style (AR PL UMing, modified), and bitmaps from 23 to "
                "128 px drawn from them, so that a pixel is one screen pixel at every size.")


def jis(u):
    a, b = chr(u).encode("euc_jp")
    return (a & 0x7F) << 8 | b & 0x7F


def bdf_kana(path, size):
    """{codepoint: size x size image} from a JIS X 0208 BDF font."""
    want, out, enc, rows = {jis(u): u for u in KANA}, {}, None, None
    with open(path, encoding="latin-1") as fh:
        for line in fh:
            w = line.split()
            if not w:
                continue
            if w[0] == "FONT_ASCENT":
                asc = int(w[1])
            elif w[0] == "ENCODING":
                enc = int(w[1])
            elif w[0] == "BBX":
                bw, bh, bx, by = map(int, w[1:])
            elif w[0] == "BITMAP":
                rows = []
            elif w[0] == "ENDCHAR":
                if enc in want:
                    im = Image.new("1", (size, size))
                    for y, r in enumerate(rows):
                        for x in range(bw):
                            if int(r, 16) >> (len(r) * 4 - 1 - x) & 1:
                                im.putpixel((bx + x, asc - by - bh + y), 1)
                    out[want[enc]] = im
                rows = None
            elif rows is not None:
                rows.append(w[0])
    return out


def uming_kana(size):
    f, out = ImageFont.truetype(UMING, size), {}
    for u in KANA:
        im = Image.new("1", (size, size))
        ImageDraw.Draw(im).text((0, round(size * .875)), chr(u), font=f, fill=1, anchor="ls")
        out[u] = im
    return out


def bitmaps():
    s = {n: uming_kana(n) for n in range(11, 17)}
    s[18] = bdf_kana(os.path.join(SRC, "ayu", "k18m.bdf"), 18)
    s[20] = bdf_kana(os.path.join(SRC, "kappa20", "k20m.bdf"), 20)
    return s


def add_kana(f):
    cmap, glyf, hmtx = f.getBestCmap(), f["glyf"], f["hmtx"]
    if REQUIRED[0] in cmap:
        return
    um = TTFont(UMING, fontNumber=0)
    ugs, ucm = um.getGlyphSet(), um.getBestCmap()
    bold = f["head"].macStyle & 1               # since version 3: as bold as the kanji
    tracer = Tracer(UMING)
    order = list(f.getGlyphOrder())
    names = ["uni%04X" % u for u in KANA]
    f.setGlyphOrder(order + names)
    glyf.glyphOrder = f.getGlyphOrder()
    for u, n in zip(KANA, names):
        pen = TTGlyphPen(None)
        ugs[ucm[u]].draw(TransformPen(pen, (2, 0, 0, 2, 0, 0)))
        g = glyf.glyphs[n] = pen.glyph()
        if bold and g.numberOfContours:
            g = glyf.glyphs[n] = Glyph(tracer.glyph(u, True)[0])
            g.expand(glyf)
        g.recalcBounds(glyf)
        hmtx.metrics[n] = (WIDE, g.xMin if g.numberOfContours else 0)
    for t in f["cmap"].tables:
        if t.isUnicode():
            t.cmap.update(zip(KANA, names))

    src = bitmaps()
    first = len(order)
    for strike, data in zip(f["EBLC"].strikes, f["EBDT"].strikeData):
        ppem = strike.bitmapSizeTable.ppemY
        sizes = [n for n in src if n <= ppem]
        if not sizes:
            continue                            # 10 px: no source, so outlines
        size = max(sizes)
        latin = strike.indexSubTables[0]
        m = copy.copy(latin.metrics)
        m.width = m.horiAdvance = 2 * latin.metrics.horiAdvance
        m.vertBearingX = -(m.width // 2)
        m.horiBearingX = 0                      # italic Latin starts left of its cell
        dx, dy = (m.width - size) // 2, (m.height - size + 1) // 2
        sub = copy.copy(latin)
        sub.metrics, sub.names = m, names
        sub.firstGlyphIndex, sub.lastGlyphIndex = first, first + len(names) - 1
        for u, n in zip(KANA, names):
            im = Image.new("1", (m.width, m.height))
            im.paste(src[size][u], (dx, dy))
            if bold:
                im = Image.fromarray(bolder(np.array(im)))
            bits = "".join("1" if p else "0" for p in im.tobytes("raw", "L"))
            bits += "0" * (-len(bits) % 8)
            g = data[n] = ebdt_bitmap_format_5(b"", f)
            g.data = g.imageData = int(bits, 2).to_bytes(len(bits) // 8, "big")
        sub.imageSize = len(g.data)
        strike.indexSubTables.append(sub)
        line = strike.bitmapSizeTable.hori
        line.widthMax = max(line.widthMax, m.width)

    o = f["OS/2"]
    assert o.ulCodePageRange1 & 1 << 17         # JIS
    o.ulUnicodeRange2 |= 1 << 16 | 1 << 17 | 1 << 18    # CJK marks, hiragana, katakana
    o.usLastCharIndex = max(f.getBestCmap())
    f["post"].isFixedPitch = 1

    for n in f["name"].names:
        if n.nameID == 10:
            n.string = n.toUnicode() + NOTICE


def drop_large_sizes(f):
    """Take out what build_large_pixels.py adds; outlines are replaced by every builder."""
    keep = [i for i, s in enumerate(f["EBLC"].strikes) if s.bitmapSizeTable.ppemY <= LARGEST_DRAWN]
    if len(keep) == len(f["EBLC"].strikes):
        return
    f["EBDT"].strikeData = [f["EBDT"].strikeData[i] for i in keep]
    f["EBLC"].strikes = [f["EBLC"].strikes[i] for i in keep]
    for tag in ("fpgm", "prep", "cvt "):
        if tag in f:
            del f[tag]
    for n in f["name"].names:
        if n.nameID == 10:
            n.string = n.toUnicode().replace(LARGE_NOTICE, "")


def load_without_kana(path):
    """Open a font with the kana taken out again, to build other fonts from it."""
    f = TTFont(path, recalcTimestamp=False)
    drop_large_sizes(f)
    names = {f.getBestCmap().get(u) for u in KANA} - {None}
    if not names:
        return f
    f["glyf"], f["hmtx"], f["EBDT"]             # load before the order changes
    order = [n for n in f.getGlyphOrder() if n not in names]
    for strike, data in zip(f["EBLC"].strikes, f["EBDT"].strikeData):
        strike.indexSubTables = [t for t in strike.indexSubTables if not names & set(t.names)]
        strike.bitmapSizeTable.hori.widthMax = max(t.metrics.width for t in strike.indexSubTables)
        for n in names & set(data):
            del data[n]
    for t in f["cmap"].tables:
        t.cmap = {u: n for u, n in t.cmap.items() if n not in names}
    for n in names:
        del f["glyf"].glyphs[n], f["hmtx"].metrics[n]
    f.setGlyphOrder(order)
    f["glyf"].glyphOrder = order
    f["OS/2"].ulUnicodeRange2 &= ~(7 << 16)
    f["OS/2"].usLastCharIndex = max(f.getBestCmap())
    for n in f["name"].names:
        if n.nameID == 10:
            n.string = n.toUnicode().replace(NOTICE, "")
    return f


def save_both(f, path):
    f.save(path)
    c = TTCollection()
    c.fonts = [TTFont(path)]
    c.save(path[:-4] + ".ttc")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        font = TTFont(p)
        add_kana(font)
        save_both(font, p)
