#!/usr/bin/env python3
"""Last step: give all twelve fonts Chinese, Japanese and Korean, Hindi and symbols.

It appends characters behind the finished ones, which stay as they are:
  - symbols and halfwidth katakana, one cell wide, with pixels in every size the font has
  - Devanagari, with the joined forms and rules that Hindi needs (devanagari.py)
  - Chinese characters, kana marks, bopomofo, Hangul and fullwidth forms, two cells wide,
    with pixels from 11 to 22 px and outlines above
In the Pixel fonts all of them have strokes one pixel wide above 22 px too (skeletons.py).
The tables are written directly, because some 40,000 characters in twelve sizes are too
many for font objects. Sizes that share a drawing share its bytes.

Chinese characters have Japanese shapes where Japanese uses them, and text marked as
Chinese gets the Chinese ones. No MS Mincho data is read or used.

Usage: python3 tools/build_world.py   (in the build folder, see build_all.py)
"""
import io
import os
import struct
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor

import freetype
import numpy as np
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.sfnt import SFNTWriter

import devanagari
import skeletons
import symbols
from build_large_pixels import LARGEST, STYLES
from kana import KANA
from wide_sources import (BATANG, CN, HANAZONO, JAPANESE, KOREAN, SIZES, SRC, UMING, Outlines, Tracer, bdf,
                          bolder, compiled)

VERSION = "3.000"
FAMILIES = ("Open Mincho Mono", "Open Mincho Mono Crisp", "Open Mincho Mono Pixel")
CELL, WIDE = 1024, 2048
# Which drawn size each pixel size uses for two-cell characters.
USES = {11: 12, 12: 12, 13: 14, 14: 14, 15: 14, 16: 16, 17: 16, 18: 18, 19: 18, 20: 20, 21: 20, 22: 20}
NOTICE = (" Version 3.000, made 2026-12-31: added symbols and box drawing (drawn for this font); Devanagari "
          "(redrawn from the public domain ind24 fonts of intlfonts); Japanese kanji from Hanazono Mincho and, "
          "in pixels, Shinonome, Ayu and Kappa; other Chinese characters, bopomofo and fullwidth forms from AR PL "
          "UMing; Hangul from Baekmuk Batang; halfwidth katakana from Hanazono Mincho, Shinonome, Ayu and Kappa. "
          "Cyrillic outlines from Hanazono Mincho. All scaled, and thickened in the bold styles. Baekmuk Batang, "
          "Baekmuk Dotum, Baekmuk Gulim, and Baekmuk Headline are registered trademarks owned by Kim Jeong-Hwan. "
          "See the licence files that come with the font.")

# The same above 22 px in the Pixel fonts; other sizes come from outlines with instructions.
LARGE = {ppem: ppem & ~1 for ppem in range(24, 34)}
THINNED = (" In the Pixel fonts, the strokes of all these characters were reduced to their middle lines, one pixel "
           "wide (two in bold).")

COPYRIGHT = (" Hangul from Baekmuk Batang, Copyright (c) 1986-2002 Kim Jeong-Hwan. Kanji and Cyrillic outlines from "
             "Hanazono Mincho, Copyright 2008-2017 GlyphWiki Project. Shinonome and intlfonts (public domain).")


def encodable(encoding, first=0x4E00, last=0xA000, length=2):
    out = set()
    for u in range(first, last):
        try:
            if len(chr(u).encode(encoding)) == length:
                out.add(u)
        except UnicodeEncodeError:
            pass
    return out


# --- outlines ----------------------------------------------------------------

def from_path(path):
    path.convertConicsToQuads()
    pen = TTGlyphPen(None)
    path.draw(Cu2QuPen(pen, 1))
    g = pen.glyph()
    if not g.numberOfContours:
        return b"", 0
    g.coordinates.toInt()
    return compiled(list(g.coordinates), list(g.flags), list(g.endPtsOfContours))


# --- the characters -------------------------------------------------------------

class Group:
    """Characters of one width that follow each other in the font.

    bitmaps maps a pixel size to (picture width, height, left, top above the baseline, advance,
    key, list of pictures); sizes with the same key share their bytes."""

    def __init__(self, names, advance):
        self.names, self.advance = names, advance
        self.outlines, self.bitmaps, self.cropped = [], {}, {}


def wide_plan():
    """[(glyph name, codepoints, outline source, code)] of all two-cell characters."""
    japanese = encodable("euc_jp")
    chinese = encodable("gb2312") | encodable("big5")
    um, ha, ba = Tracer(UMING, CN), Tracer(HANAZONO), Tracer(BATANG)
    out = []
    for u in range(0x4E00, 0xA000):
        src = "hana" if u in japanese or not um.has(u) else "uming"
        if src == "uming" or ha.has(u):
            out.append((f"uni{u:04X}", u, src))
    out += [(f"uni{u:04X}.zh", u, "uming") for u in sorted(japanese & chinese) if um.has(u)]
    out += [(f"uni{u:04X}", u, "uming") for u in range(0x3400, 0x4DC0) if um.has(u)]
    out += [(f"uni{u:04X}", u, "hana") for u in range(0xF900, 0xFB00) if ha.has(u)]
    out += [(f"uni{u:04X}", u, "batang") for u in [*range(0x3131, 0x318F), *range(0xAC00, 0xD7A4)] if ba.has(u)]
    marks = [*range(0x3000, 0x3040), *range(0x3094, 0x309B), 0x309F, 0x30A0, *range(0x30F7, 0x30FB), 0x30FF,
             *range(0x3105, 0x312E), *range(0xFF01, 0xFF61), *range(0xFFE0, 0xFFE7)]
    for u in marks:
        if u not in KANA and unicodedata.category(chr(u)) not in ("Mn", "Mc", "Cn"):
            if um.has(u):
                out.append((f"uni{u:04X}", u, "uming"))
            elif ha.has(u):
                out.append((f"uni{u:04X}", u, "hana"))
    return out


def wide_part(job):
    """Outlines or pictures of all wide characters; one task for one worker."""
    kind, bold = job
    plan = PLAN
    if kind == "outlines":
        t = {"uming": Tracer(UMING, CN), "hana": Tracer(HANAZONO), "batang": Tracer(BATANG)}
        return [t[src].glyph(u, bold) for _, u, src in plan]
    size = kind
    ja, ko = bdf(JAPANESE[size], size, "euc_jp"), bdf(KOREAN[size], size, "euc_kr")
    t = {"uming": Outlines(UMING, CN, own=True), "hana": Outlines(HANAZONO), "batang": Outlines(BATANG)}
    out = []
    for name, u, src in plan:
        ch = chr(u)
        if src == "batang" and ch in ko:
            im = ko[ch]
        elif src != "batang" and ch in ja and not name.endswith(".zh") and not 0x3400 <= u < 0x4E00:
            im = ja[ch]
        else:
            im = t[src].picture(ch, size)
        out.append(np.packbits((bolder(im) if bold else im).reshape(-1)).tobytes())
    return out


KATAKANA = list(range(0xFF61, 0xFFA0))
FACES = {"uming": (UMING, CN), "hana": (HANAZONO, 0), "batang": (BATANG, 0)}


def middle_lines(chars):
    """[(source, codepoint)] to their middle lines; a piece of work for one worker."""
    faces = {name: freetype.Face(*where) for name, where in FACES.items()}
    return [skeletons.lines(faces[src], chr(u)) for src, u in chars]


def thin_pictures(job):
    size, bold, drawings = job
    return [np.packbits(skeletons.picture(d, size, size, bold).reshape(-1)).tobytes() for d in drawings]


def in_pieces(pool, function, items, wrap=lambda piece: piece, n=600):
    pieces = [wrap(items[i:i + n]) for i in range(0, len(items), n)]
    return [x for part in pool.map(function, pieces) for x in part]


def thin_data(pool):
    """Fill DATA with what the Pixel fonts need."""
    todo = [(src, u) for _, u, src in PLAN] + [("hana", u) for u in KATAKANA]
    found = in_pieces(pool, middle_lines, todo)
    DATA["lines"], DATA["katakana"] = found[:len(PLAN)], found[len(PLAN):]
    for bold in (False, True):
        for size in sorted(set(LARGE.values())):
            DATA["thin", size, bold] = in_pieces(pool, thin_pictures, DATA["lines"], lambda d: (size, bold, d))


def katakana_pictures():
    """Halfwidth katakana: {size: (ascent, {codepoint: picture})}."""
    files = {12: "shinonome/shnm6x12r.bdf", 14: "shinonome/shnm7x14r.bdf", 16: "shinonome/shnm8x16r.bdf",
             18: "ayu/9x18rkm.bdf", 20: "kappa20/10x20rkm.bdf"}
    out = {}
    for size, path in files.items():
        chars, rows, asc = {}, None, 0
        for line in open(os.path.join(SRC, path), encoding="latin-1"):
            w = line.split()
            if not w:
                continue
            if w[0] == "FONT_ASCENT":
                asc = int(w[1])
            elif w[0] == "ENCODING":
                code = int(w[1])
            elif w[0] == "BBX":
                bw, bh, bx, by = map(int, w[1:])
            elif w[0] == "BITMAP":
                rows = []
            elif w[0] == "ENDCHAR":
                if 0xA1 <= code <= 0xDF:
                    im = np.zeros((size, size // 2), bool)
                    for y, r in enumerate(rows):
                        for x in range(bw):
                            if int(r, 16) >> (len(r) * 4 - 1 - x) & 1:
                                im[asc - by - bh + y, bx + x] = True
                    chars[code - 0xA1 + 0xFF61] = im
                rows = None
            elif rows is not None:
                rows.append(w[0])
        out[size] = asc, chars
    return out


# --- symbols, for one font ------------------------------------------------------

def symbol_group(family, bold, strikes):
    """Symbols with pixels in all the font's sizes: {ppem: (cell, height, ascent)}."""
    g = Group([f"uni{u:04X}" for u in symbols.ALL], CELL)
    g.outlines = [from_path(symbols.outline(u, bold)) for u in symbols.ALL]
    one_pixel = family.endswith("Pixel")
    for ppem, (cell, height, ascent) in strikes.items():
        weight = 2 if bold and ppem > 22 else 1
        pen = symbols.SymbolPen(weight == 2)    # up to 22 px bold only widens upright strokes
        if ppem > 22 and family.endswith("Crisp"):
            weight = max(1, round(ppem / 32)) * (2 if bold else 1)
        small = ppem <= 22 or one_pixel
        if small:
            pen.set_strike(ppem, cell, ascent)
        pics = []
        for u in symbols.ALL:
            im = np.zeros((height, cell), bool)
            if u in symbols.GRID and chr(u) not in symbols.DRAWN:
                ink = symbols.grid_pixels(u, cell, height, weight)
            elif small:
                ink = {(x, ascent - 1 - y) for x, y in pen.symbol(chr(u))}
            else:
                ink = drawn_large(chr(u), ppem, cell, ascent, weight)
            for x, y in ink:
                if 0 <= x < cell and 0 <= y < height:
                    im[y, x] = True
            if bold and ppem <= 22 and u not in symbols.GRID:
                im = bolder(im)
            pics.append(im)
        if ppem <= 22:
            g.bitmaps[ppem] = (cell, height, 0, ascent, cell, ("symbols", ppem),
                               [np.packbits(p.reshape(-1)).tobytes() for p in pics])
        else:
            g.cropped[ppem] = [cropped(p, ascent, cell) for p in pics]
    return g


def drawn_large(char, ppem, cell, ascent, weight):
    """Strokes as thick as the letters of the Crisp fonts: the fine drawing under a square pen."""
    pen = symbols.SymbolPen(False)
    pen.set_strike(ppem, cell, ascent)
    inside = cell - weight + 1                  # the pen grows right and up
    pen.cell = inside
    pen.highest -= weight - 1
    pen.knots = [(u, y if u <= 0 else y - weight + 1) for u, y in pen.knots]
    return {(x + i, ascent - 1 - y - j) for x, y in pen.symbol(char) for i in range(weight) for j in range(weight)}


def cropped(im, ascent, advance, shift=0):
    ys, xs = np.nonzero(im)
    if not len(ys):
        return struct.pack(">BBbbB", 0, 0, 0, 0, advance)
    top, left = ys.min(), xs.min()
    part = im[top:ys.max() + 1, left:xs.max() + 1]
    return (struct.pack(">BBbbB", part.shape[0], part.shape[1], left + shift, ascent - top, advance)
            + np.packbits(part.reshape(-1)).tobytes())


# --- writing the font -----------------------------------------------------------

def strike_list(eblc):
    n = struct.unpack(">L", eblc[4:8])[0]
    return [eblc[8 + 48 * i:56 + 48 * i] for i in range(n)]


def with_bitmaps(eblc, ebdt, groups):
    """New EBLC and EBDT with the groups' pictures added; groups is [(first glyph, Group)]."""
    records, blocks, extra, shared = [], [], [], {}
    end = len(ebdt)
    n = len(strike_list(eblc))
    for rec in strike_list(eblc):
        rec = bytearray(rec)
        offset, size, count = struct.unpack(">LLL", rec[:12])
        block = eblc[offset:offset + size]
        ppem = rec[44]
        array = [struct.unpack(">HHL", block[8 * i:8 * i + 8]) for i in range(count)]
        tables = block[8 * count:]
        added = []
        for first, g in groups:
            last = first + len(g.names) - 1
            if ppem in g.bitmaps:
                w, h, left, top, advance, key, pics = g.bitmaps[ppem]
                key = (first, key)
                if key not in shared:
                    shared[key] = end
                    data = b"".join(pics)
                    assert len(data) == len(pics) * len(pics[0])
                    extra.append(data)
                    end += len(data)
                table = struct.pack(">HHLLBBbbBbbB", 2, 5, shared[key], len(pics[0]), h, w, left, top, advance,
                                    -(advance // 2), 0, ppem)
                rec[16 + 2] = max(rec[16 + 2], w)
            elif ppem in g.cropped:
                pics = g.cropped[ppem]
                offs = np.concatenate([[0], np.cumsum([len(p) for p in pics])]).astype(">u4")
                table = struct.pack(">HHL", 1, 2, end) + offs.tobytes()
                extra.extend(pics)
                end += int(offs[-1])
            else:
                continue
            added.append((first, last, table))
        shift = 8 * len(added)
        array = [(a, b, o + shift) for a, b, o in array]
        at = 8 * (len(array) + len(added)) + len(tables)
        for first, last, table in added:
            array.append((first, last, at))
            tables += table
            at += len(table)
        block = b"".join(struct.pack(">HHL", *a) for a in array) + tables
        rec[8:12] = struct.pack(">L", len(array))
        rec[4:8] = struct.pack(">L", len(block))
        rec[40:44] = struct.pack(">HH", array[0][0], array[-1][1])
        records.append(rec)
        blocks.append(block)
    at = 8 + 48 * n
    for rec, block in zip(records, blocks):
        rec[0:4] = struct.pack(">L", at)
        at += len(block)
    return eblc[:8] + b"".join(records) + b"".join(blocks), ebdt + b"".join(extra)


def features(font, plan):
    """GSUB, GPOS and GDEF: Devanagari, and Chinese shapes for text marked as Chinese."""
    pairs = [name[:-3] for name, _, _ in plan if name.endswith(".zh")]
    zh = "\n".join(f"sub {n} by {n}.zh;" for n in pairs)
    text = devanagari.feature_text() + f"""
lookup CHINESE {{ {zh} }} CHINESE;
feature locl {{
  script hani;
  language ZHS; lookup CHINESE;
  language ZHT; lookup CHINESE;
  language ZHH; lookup CHINESE;
}} locl;
"""
    addOpenTypeFeaturesFromString(font, "languagesystem DFLT dflt;\nlanguagesystem hani dflt;\n"
                                  "languagesystem dev2 dflt;\nlanguagesystem deva dflt;\n" + text)


def build(job):
    family, style = job
    bold = "Bold" in style
    path = f"{family}{style}.ttf"
    font = TTFont(path, recalcTimestamp=False)
    old = font.getGlyphOrder()
    reader = font.reader
    raw = {t: reader[t] for t in reader.keys()}

    strikes = {}
    for rec in strike_list(raw["EBLC"]):
        ppem = rec[44]
        first = font["EBLC"].strikes[len(strikes)].indexSubTables[0] if ppem <= 22 else None
        cell = (ppem + 1) // 2
        if first is not None:
            m = first.metrics
            strikes[ppem] = cell, m.height, m.horiBearingY
        else:
            ascent = round(ppem * .875)
            strikes[ppem] = cell, ppem, ascent

    pixel = family.endswith("Pixel")
    bar_glyph = None
    if pixel:
        functions = font["maxp"].maxFunctionDefs
        raw["fpgm"], raw["prep"], raw["cvt "], call = skeletons.tables(
            raw["fpgm"], raw["prep"], raw["cvt "], functions, bold)
        bar_glyph = lambda drawing: skeletons.glyph(drawing, call, bold)

    groups = [symbol_group(family, bold, strikes)]
    kata = Group([f"uni{u:04X}" for u in KATAKANA], CELL)
    hana = Tracer(HANAZONO)
    kata.outlines = [bar_glyph(d) for d in DATA["katakana"]] if pixel else [hana.glyph(u, bold) for u in KATAKANA]
    groups.append(kata)
    wide = Group([n for n, _, _ in PLAN], WIDE)
    wide.outlines = [bar_glyph(d) for d in DATA["lines"]] if pixel else DATA["outlines", bold]
    groups.append(wide)
    pictures = katakana_pictures()
    for ppem, size in USES.items():
        cell, height, ascent = strikes[ppem]
        top = ascent - (height - size + 1) // 2
        asc, chars = pictures[size]
        kata.bitmaps[ppem] = (size // 2, size, (cell - size // 2) // 2, top, cell, size,
                              [np.packbits((bolder(chars[u]) if bold else chars[u]).reshape(-1)).tobytes()
                               for u in KATAKANA])
        wide.bitmaps[ppem] = (size, size, cell - size // 2, top, 2 * cell, size, DATA[size, bold])
    if pixel:
        for ppem, (cell, height, ascent) in strikes.items():
            if ppem > 22:
                kata.cropped[ppem] = [cropped(skeletons.picture(d, ppem, cell, bold), ascent, cell)
                                      for d in DATA["katakana"]]
        for ppem, size in LARGE.items():
            cell, height, ascent = strikes[ppem]
            wide.bitmaps[ppem] = (size, size, cell - size // 2, ascent - (height - size + 1) // 2, 2 * cell, size,
                                  DATA["thin", size, bold])
    groups += devanagari.groups(bold, strikes, Group, from_path, bar_glyph, cropped)

    # Names, characters and joining rules through fontTools, on a font without outlines.
    order = old + [n for g in groups for n in g.names]
    assert len(order) == len(set(order)) < 65535, len(order)
    cmap = dict(font.getBestCmap())
    for g in groups:
        for n in g.names:
            if n.startswith("uni") and len(n) == 7 and int(n[3:], 16) not in cmap:
                cmap[int(n[3:], 16)] = n
    small = TTFont()
    small.setGlyphOrder(order)
    for tag in ("head", "hhea", "OS/2", "name", "post", "maxp"):
        small[tag] = font[tag]
    small["cmap"] = c = newTable("cmap")
    c.tableVersion, c.tables = 0, []
    for pid, eid in ((0, 3), (3, 1)):
        t = type(font["cmap"].tables[0]).newSubtable(4)
        t.platformID, t.platEncID, t.language, t.cmap = pid, eid, 0, cmap
        c.tables.append(t)
    for t in font["cmap"].tables:               # keep the Mac table for old programs
        if not t.isUnicode():
            c.tables.append(t)
    features(small, PLAN)
    finish_info(small, cmap, family, style)

    # Outlines and widths, appended to the bytes that are there.
    glyf = raw["glyf"]
    long_loca = font["head"].indexToLocFormat
    loca = (np.frombuffer(raw["loca"], ">u4") if long_loca else np.frombuffer(raw["loca"], ">u2").astype("u4") * 2)
    glyf = glyf[:int(loca[-1])]
    glyf += b"\0" * (-len(glyf) % 4)
    at, offs, parts = len(glyf), [], []
    n_h = font["hhea"].numberOfHMetrics
    metrics = raw["hmtx"][:4 * n_h]
    rest = raw["hmtx"][4 * n_h:]
    last_width = struct.unpack(">H", metrics[-4:-2])[0]
    metrics += b"".join(struct.pack(">H", last_width) + rest[i:i + 2] for i in range(0, len(rest), 2))
    more = []
    points = contours = 0
    for g in groups:
        assert len(g.outlines) == len(g.names)
        for data, lsb in g.outlines:
            offs.append(at)
            parts.append(data)
            at += len(data)
            more.append(struct.pack(">Hh", g.advance, lsb))
            if data:
                k = struct.unpack(">h", data[:2])[0]
                contours = max(contours, k)
                points = max(points, struct.unpack(">H", data[8 + 2 * k:10 + 2 * k])[0] + 1)
    offs.append(at)
    raw["glyf"] = glyf + b"".join(parts)
    raw["loca"] = loca[:-1].astype(">u4").tobytes() + np.array(offs, ">u4").tobytes()
    raw["hmtx"] = metrics + b"".join(more)
    raw["EBLC"], raw["EBDT"] = with_bitmaps(raw["EBLC"], raw["EBDT"], [
        (len(old) + sum(len(h.names) for h in groups[:i]), g) for i, g in enumerate(groups)])

    small["head"].indexToLocFormat = 1
    small["hhea"].numberOfHMetrics = len(order)
    small["hhea"].advanceWidthMax = WIDE
    m = small["maxp"]
    m.numGlyphs = len(order)
    m.maxPoints, m.maxContours = max(m.maxPoints, points), max(m.maxContours, contours)
    if pixel:
        m.maxFunctionDefs += skeletons.FUNCTIONS
        m.maxStackElements += 16
    small["post"].formatType = 3.0
    small.recalcBBoxes = False
    for tag in small.keys():
        if tag == "GlyphOrder":
            continue
        table = small[tag]
        if tag == "hhea":
            raw[tag] = table_bytes(table)
        elif tag == "maxp":
            raw[tag] = maxp_bytes(table)
        else:
            raw[tag] = table.compile(small)
    write(path, raw)
    return path


def table_bytes(table):
    from fontTools.misc import sstruct
    from fontTools.ttLib.tables import _h_h_e_a
    table.tableVersion = 0x00010000
    return sstruct.pack(_h_h_e_a.hheaFormat, table)


def maxp_bytes(table):
    from fontTools.misc import sstruct
    from fontTools.ttLib.tables import _m_a_x_p
    return sstruct.pack(_m_a_x_p.maxpFormat_0_5, table) + sstruct.pack(_m_a_x_p.maxpFormat_1_0_add, table)


def finish_info(font, cmap, family, style):
    o = font["OS/2"]
    from fontTools.ttLib.tables.O_S_2f_2 import intersectUnicodeRanges
    bits = intersectUnicodeRanges(cmap)
    bits.discard(57)
    for b in bits:
        name = f"ulUnicodeRange{b // 32 + 1}"
        setattr(o, name, getattr(o, name) | 1 << b % 32)
    # Code pages: Japanese, simplified Chinese, Korean, traditional Chinese.
    o.ulCodePageRange1 |= 1 << 17 | 1 << 18 | 1 << 19 | 1 << 20
    o.usFirstCharIndex, o.usLastCharIndex = min(cmap), max(cmap)
    o.usMaxContext = max(getattr(o, "usMaxContext", 0), 4)
    font["head"].fontRevision = float(VERSION)
    with open(os.path.join(SRC, "baekmuk", "COPYRIGHT")) as fh:
        baekmuk = " ".join(fh.read().split())   # must be in every copy
    was = font["name"].getDebugName(5).split()[-1]
    for rec in font["name"].names:
        if rec.nameID in (3, 5):
            rec.string = rec.toUnicode().replace(was, VERSION)
        elif rec.nameID == 10:
            rec.string = rec.toUnicode() + NOTICE + (THINNED if family.endswith("Pixel") else "")
        elif rec.nameID == 0:
            rec.string = rec.toUnicode() + COPYRIGHT
        elif rec.nameID == 13:
            rec.string = rec.toUnicode() + " Hangul: " + baekmuk


def write(path, tables):
    head = bytearray(tables["head"])
    head[8:12] = b"\0\0\0\0"
    tables["head"] = bytes(head)
    for collection in (False, True):
        out = path[:-4] + ".ttc" if collection else path
        with open(out, "wb") as fh:
            if collection:                      # one font behind a collection header
                fh.write(struct.pack(">4sHHLL", b"ttcf", 1, 0, 1, 16))
            data = io.BytesIO()
            w = SFNTWriter(data, len(tables), "\0\1\0\0")
            for tag in sorted(tables):
                w[tag] = tables[tag]
            w.close()
            data = bytearray(data.getvalue())
            if collection:
                for i in range(len(tables)):
                    p = 12 + 16 * i + 8
                    data[p:p + 4] = struct.pack(">L", struct.unpack(">L", data[p:p + 4])[0] + 16)
            fh.write(data)


PLAN, DATA = None, {}


def main():
    global PLAN
    PLAN = wide_plan()
    print(len(PLAN), "two-cell characters")
    fonts = [(f, s) for f in FAMILIES for s in STYLES]
    if len(sys.argv) > 1:
        fonts = [(f, s) for f, s in fonts if f + s in sys.argv[1:]]
    jobs = [(kind, bold) for bold in (False, True) for kind in ("outlines", *SIZES)]
    with ProcessPoolExecutor() as pool:
        for job, result in zip(jobs, pool.map(wide_part, jobs)):
            DATA[job] = result
        if any(f.endswith("Pixel") for f, _ in fonts):
            thin_data(pool)
    with ProcessPoolExecutor() as pool:
        for done in pool.map(build, fonts):
            print("built", done)


if __name__ == "__main__":
    main()
