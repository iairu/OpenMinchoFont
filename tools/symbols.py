"""Arrows, mathematical signs, box drawing, shapes and currency signs, all one cell wide.

Drawn for this font. The notation is that of strokes.py (a cell is 100 wide, the
baseline is 0, capitals are 133 high, the line reaches from -25 to 175), with three more:
  "#x,y x,y ..."  a filled polygon
  "@x,y,r"        a filled disc
  "o x,y,r"       a ring
From these come the pixels of every size and the outlines. Box drawing and blocks fill
their cell exactly, so that neighbours join. No MS Mincho data.
"""
import math
import re

from pathops import LineCap, LineJoin, Path, PathOp, op

from build_one_pixel import LinePen, curve, walk
from strokes import S as LETTER, changed

AXIS = 66                                       # height of plus and minus

ARROW_R = "8,66 - 92,66; 66,90 - 92,66 - 66,42"
ARROW_U = "50,14 - 50,122; 26,94 - 50,122 - 74,94"
DIAG = "18,32 - 82,104; 46,104 - 82,104 - 82,64"
TWICE_R = "8,76 - 80,76; 8,56 - 80,56; 62,96 - 92,66 - 62,36"
TWICE_U = "38,14 - 38,108; 62,14 - 62,108; 18,92 - 50,126 - 82,92"
BOX = "14,24 - 86,24 - 86,108 - 14,108 - 14,24"
CHECK = "12,62 - 38,26 - 88,112"
CROSS = "16,106 - 84,26; 84,106 - 16,26"


def flipx(d):
    return re.sub(r"(-?[\d.]+),(-?[\d.]+)", lambda m: f"{100 - float(m[1]):g},{m[2]}", d)


def flipy(d, axis=AXIS):
    return re.sub(r"(-?[\d.]+),(-?[\d.]+)", lambda m: f"{m[1]},{2 * axis - float(m[2]):g}", d)


def ring(x, y, r):
    k = r                                       # x and y units are equal
    return f"{x},{y + r} h {x + k},{y} v {x},{y - r} h {x - k},{y} v {x},{y + r}"


def star(r=46, inner=.4, y=62):
    pts = []
    for i in range(10):
        a, q = math.pi / 2 + i * math.pi / 5, r if i % 2 == 0 else r * inner
        pts.append(f"{50 + q * math.cos(a):.0f},{y + q * math.sin(a):.0f}")
    return pts


DRAWN = {
    # arrows
    "→": ARROW_R, "←": flipx(ARROW_R), "↑": ARROW_U, "↓": flipy(ARROW_U, 68),
    "↔": "8,66 - 92,66; 72,86 - 92,66 - 72,46; 28,86 - 8,66 - 28,46",
    "↕": "50,6 - 50,130; 28,106 - 50,130 - 72,106; 28,30 - 50,6 - 72,30",
    "↗": DIAG, "↖": flipx(DIAG), "↘": flipy(DIAG, 68), "↙": flipx(flipy(DIAG, 68)),
    "⇒": TWICE_R, "⇐": flipx(TWICE_R), "⇑": TWICE_U, "⇓": flipy(TWICE_U, 70),
    "⇔": "24,76 - 76,76; 24,56 - 76,56; 70,94 - 94,66 - 70,38; 30,94 - 6,66 - 30,38",
    "⇕": "38,30 - 38,106; 62,30 - 62,106; 22,102 - 50,132 - 78,102; 22,34 - 50,4 - 78,34",
    "↵": "88,112 - 88,54 - 12,54; 36,78 - 12,54 - 36,30",
    "↩": "36,92 - 12,68 - 36,44; 12,68 - 62,68 h 90,46 v 62,24 - 40,24",
    "↪": "64,92 - 88,68 - 64,44; 88,68 - 38,68 h 10,46 v 38,24 - 60,24",
    "⟳": "78,92 q:68,104 50,104 h 10,62 v 50,20 h 90,62; 80,118 - 80,92 - 54,92",
    "⟲": "22,92 q:32,104 50,104 h 90,62 v 50,20 h 10,62; 20,118 - 20,92 - 46,92",
    # mathematics
    "∀": "10,133 - 50,0 - 90,133; 24,86 - 76,86", "∃": "14,133 - 84,133 - 84,0 - 14,0; 24,68 - 84,68",
    "∂": "24,116 q:36,133 52,133 h 88,80 v 46,0 h 10,40 v 48,80 q:76,80 86,56",
    "∅": ring(50, 62, 42) + "; 14,8 - 86,116", "∆": "50,130 - 92,0 - 8,0 - 50,130",
    "∇": "50,0 - 92,130 - 8,130 - 50,0",
    "∈": "88,112 - 50,112 h 10,66 v 50,20 - 88,20; 10,66 - 88,66",
    "∋": "12,112 - 50,112 h 90,66 v 50,20 - 12,20; 12,66 - 90,66",
    "∉": "88,112 - 50,112 h 10,66 v 50,20 - 88,20; 10,66 - 88,66; 26,0 - 74,132",
    "∏": "20,133 - 20,-10; 80,133 - 80,-10; 6,133 - 94,133; =20,-10,12; =80,-10,12",
    "∑": "88,112 - 88,133 - 12,133 - 56,62 - 12,-10 - 88,-10 - 88,12",
    "∓": "10,26 - 90,26; 10,76 - 90,76; 50,76 - 50,0".replace("10,26 - 90,26", "10,112 - 90,112"),
    "∕": "88,133 - 12,-6", "∗": "50,96 - 50,36; 24,82 - 76,50; 76,82 - 24,50",
    "∘": ring(50, 66, 18), "∙": "@50,66,9", "√": "6,56 - 24,64 - 44,0 - 94,140",
    "∞": "50,66 q:64,92 78,92 h 95,66 v 78,40 q:64,40 50,66 q:36,92 22,92 h 5,66 v 22,40 q:36,40 50,66",
    "∟": "18,120 - 18,14 - 86,14", "∠": "88,112 - 12,14 - 90,14",
    "∧": "12,14 - 50,112 - 88,14", "∨": "12,112 - 50,14 - 88,112",
    "∩": "14,14 - 14,68 v 50,110 h 86,68 - 86,14", "∪": "14,112 - 14,58 v 50,16 h 86,58 - 86,112",
    "∫": "86,130 v 70,144 h 50,118 - 50,12 v 30,-14 h 14,0",
    "∴": "@50,104,8; @20,30,8; @80,30,8", "∵": "@20,104,8; @80,104,8; @50,30,8",
    "∼": "8,56 v 28,76 q:39,76 50,66 q:61,56 72,56 h 92,76",
    "≈": "8,72 v 28,92 q:39,92 50,82 q:61,72 72,72 h 92,92; 8,36 v 28,56 q:39,56 50,46 q:61,36 72,36 h 92,56",
    "≃": "8,66 v 28,86 q:39,86 50,76 q:61,66 72,66 h 92,86; 10,40 - 90,40",
    "≅": "8,88 v 28,108 q:39,108 50,98 q:61,88 72,88 h 92,108; 10,62 - 90,62; 10,34 - 90,34",
    "≠": "10,82 - 90,82; 10,48 - 90,48; 28,10 - 72,120",
    "≡": "10,94 - 90,94; 10,65 - 90,65; 10,36 - 90,36",
    "≤": "90,122 - 12,80 - 90,38; 12,8 - 90,8", "≥": "10,122 - 88,80 - 10,38; 10,8 - 88,8",
    "≪": "52,106 - 8,66 - 52,26; 94,106 - 50,66 - 94,26", "≫": "48,106 - 92,66 - 48,26; 6,106 - 50,66 - 6,26",
    "⊂": "90,112 - 50,112 h 10,66 v 50,20 - 90,20", "⊃": "10,112 - 50,112 h 90,66 v 50,20 - 10,20",
    "⊆": "90,122 - 50,122 h 10,80 v 50,38 - 90,38; 10,8 - 90,8",
    "⊇": "10,122 - 50,122 h 90,80 v 50,38 - 10,38; 10,8 - 90,8",
    "⊕": ring(50, 66, 42) + "; 8,66 - 92,66; 50,108 - 50,24", "⊗": ring(50, 66, 42) + "; 21,95 - 79,37; 79,95 - 21,37",
    "⊥": "50,122 - 50,10 - 50,10; 8,10 - 92,10", "⋅": "*50,62",
    "⋮": "*50,112; *50,62; *50,12", "⋯": "*14,62; *50,62; *86,62",
    "⌈": "80,160 - 34,160 - 34,-22", "⌉": "20,160 - 66,160 - 66,-22",
    "⌊": "34,160 - 34,-22 - 80,-22", "⌋": "66,160 - 66,-22 - 20,-22",
    "⟨": "72,160 - 30,69 - 72,-22", "⟩": "28,160 - 70,69 - 28,-22",
    # shapes
    "■": "#8,20 92,20 92,104 8,104", "□": "8,20 - 92,20 - 92,104 - 8,104 - 8,20",
    "▪": "#28,42 72,42 72,86 28,86", "▫": "28,42 - 72,42 - 72,86 - 28,86 - 28,42",
    "▲": "#50,112 94,20 6,20", "△": "50,112 - 94,20 - 6,20 - 50,112",
    "▼": "#50,20 94,112 6,112", "▽": "50,20 - 94,112 - 6,112 - 50,20",
    "▶": "#10,112 92,66 10,20", "▷": "10,112 - 92,66 - 10,20 - 10,112",
    "◀": "#90,112 8,66 90,20", "◁": "90,112 - 8,66 - 90,20 - 90,112",
    "▴": "#50,92 80,42 20,42", "▵": "50,92 - 80,42 - 20,42 - 50,92",
    "▾": "#50,42 80,92 20,92", "▿": "50,42 - 80,92 - 20,92 - 50,42",
    "▸": "#26,98 78,66 26,34", "▹": "26,98 - 78,66 - 26,34 - 26,98",
    "◂": "#74,98 22,66 74,34", "◃": "74,98 - 22,66 - 74,34 - 74,98",
    "◆": "#50,112 94,66 50,20 6,66", "◇": "50,112 - 94,66 - 50,20 - 6,66 - 50,112",
    "◊": "50,130 - 86,62 - 50,-6 - 14,62 - 50,130",
    "●": "@50,64,42", "○": "o50,64,42", "◎": "o50,64,42; o50,64,20", "◦": "o50,64,16", "◉": "o50,64,42; @50,64,22",
    "★": "#" + " ".join(star()), "☆": " - ".join(star() + star()[:1]),
    # signs of user interfaces
    "⏴": "#78,104 20,66 78,28", "⏵": "#22,104 80,66 22,28", "⏶": "#50,100 90,38 10,38", "⏷": "#50,32 90,94 10,94",
    "⏸": "#18,24 40,24 40,108 18,108; #60,24 82,24 82,108 60,108", "⏹": "#12,28 88,28 88,104 12,104",
    "⏺": "@50,66,38", "☰": "10,102 - 90,102; 10,66 - 90,66; 10,30 - 90,30",
    "☐": BOX, "☑": BOX + "; 28,66 - 44,44 - 74,92", "☒": BOX + "; 30,88 - 70,44; 70,88 - 30,44",
    "✓": CHECK, "✔": "#8,66 22,76 38,50 80,118 94,110 42,18",
    "✕": CROSS, "✗": "14,102 q:46,72 86,20; 86,112 q:52,80 18,22",
    "✖": "#12,98 26,112 50,84 74,112 88,98 64,66 88,34 74,20 50,48 26,20 12,34 36,66",
    "✘": "#10,96 24,108 50,80 80,118 92,108 62,68 90,30 78,18 52,52 24,18 10,28 38,66",
    "♠": "#50,118 88,70 92,52 84,38 70,36 56,46 66,14 34,14 44,46 30,36 16,38 8,52 12,70",
    "♣": "@50,92,22; @26,54,22; @74,54,22; #46,70 54,70 66,14 34,14",
    "♥": "@28,86,22; @72,86,22; #7,78 93,78 50,16", "♦": "#50,120 88,66 50,12 12,66",
    "♪": "44,24 - 44,120 q:80,110 80,76; @30,24,15", "♫": "30,24 - 30,120 - 88,110 - 88,16; @18,24,13; @76,16,13",
    # typography
    "‐": "22,62 - 78,62", "‑": "22,62 - 78,62", "‒": "6,62 - 94,62", "―": "0,62 - 100,62",
    "‖": "28,160 - 28,-22; 72,160 - 72,-22", "‰": "", "′": "60,150 - 42,104", "″": "44,150 - 26,104; 78,150 - 60,104",
    "‴": "34,150 - 20,104; 62,150 - 48,104; 90,150 - 76,104", "⁄": "88,133 - 12,-6",
    "№": "8,0 - 8,133 - 54,0 - 54,133; o80,96,16; 64,50 - 96,50",
    "℃": "o16,118,14; 94,122 q:86,133 74,133 h 38,66 v 74,0 q:88,0 95,20; 94,122 - 94,104",
    "℉": "o16,118,14; 48,133 - 48,0; 40,133 - 94,133 - 94,108; 48,70 - 82,70; =48,0,12",
    # currency
    "₫": LETTER["d"] + "; 56,112 - 96,112; 20,-20 - 84,-20",
    "₹": "12,133 - 92,133; 12,102 - 92,102; 12,133 - 40,133 h 72,102 v 40,70 - 12,70 - 74,0",
    "₴": "18,112 q:28,133 52,133 h 84,102 q:84,84 50,68 q:16,52 16,30 v 50,0 q:72,0 84,22; 4,80 - 96,80; 4,54 - 96,54",
    "₽": "28,133 - 28,0; 14,133 - 56,133 h 94,96 v 56,60 - 8,60; 8,32 - 62,32; =28,0,14",
    "₩": "10,133 - 28,0 - 50,133 - 72,0 - 90,133; 0,82 - 100,82; 0,54 - 100,54",
    "₺": "34,133 - 34,0 - 44,0 h 92,56; 10,62 - 72,92; 10,36 - 72,66",
    "₿": LETTER["B"] + "; 38,133 - 38,152; 60,133 - 60,152; 38,0 - 38,-18; 60,0 - 60,-18",
    "₱": "24,133 - 24,0; 10,133 - 54,133 h 90,98 v 54,62 - 24,62; 0,110 - 100,110; 0,86 - 100,86; =24,0,14",
    "₪": "14,0 - 14,118 - 40,118 h 60,96 - 60,38; 86,118 - 86,22 v 66,0 - 38,0 - 38,82",
}
DRAWN["↻"], DRAWN["↺"] = DRAWN["⟳"], DRAWN["⟲"]
DRAWN["‰"] = ("66,133 - 14,0; o18,106,16; o52,22,16; o84,22,16")

# Box drawing: weight of the arm towards left, up, right, down (1 light, 2 heavy, 3 double).
ARMS = dict(zip(range(0x2500, 0x2504), ((1, 0, 1, 0), (2, 0, 2, 0), (0, 1, 0, 1), (0, 2, 0, 2))))
_rows = {
    0x250C: "0011 0021 0012 0022", 0x2510: "1001 2001 1002 2002", 0x2514: "0110 0120 0210 0220",
    0x2518: "1100 2100 1200 2200",
    0x251C: "0111 0121 0211 0112 0212 0221 0122 0222", 0x2524: "1101 2101 1201 1102 1202 2201 2102 2202",
    0x252C: "1011 2011 1021 2021 1012 2012 1022 2022", 0x2534: "1110 2110 1120 2120 1210 2210 1220 2220",
    0x253C: "1111 2111 1121 2121 1211 1112 1212 2211 1221 2112 1122 2221 2122 2212 1222 2222",
    0x2550: "3030 0303 0031 0013 0033 3001 1003 3003 0130 0310 0330 3100 1300 3300 0131 0313 0333 3101 1303 3303 "
            "3031 1013 3033 3130 1310 3330 3131 1313 3333",
    0x2574: "1000 0100 0010 0001 2000 0200 0020 0002 1020 0102 2010 0201",
}
for _first, _text in _rows.items():
    for _i, _a in enumerate(_text.split()):
        ARMS[_first + _i] = tuple(map(int, _a))
DASHED = {0x2504: (3, 0, 1), 0x2505: (3, 0, 2), 0x2506: (3, 1, 1), 0x2507: (3, 1, 2), 0x2508: (4, 0, 1),
          0x2509: (4, 0, 2), 0x250A: (4, 1, 1), 0x250B: (4, 1, 2), 0x254C: (2, 0, 1), 0x254D: (2, 0, 2),
          0x254E: (2, 1, 1), 0x254F: (2, 1, 2)}
ROUND = {0x256D: (0, 0, 1, 1), 0x256E: (1, 0, 0, 1), 0x256F: (1, 1, 0, 0), 0x2570: (0, 1, 1, 0)}
SLOPES = {0x2571: "/", 0x2572: "\\", 0x2573: "/\\"}
BLOCKS = {0x2580: [(0, 4, 8, 8)], 0x2588: [(0, 0, 8, 8)], 0x2590: [(4, 0, 8, 8)], 0x2594: [(0, 7, 8, 8)],
          0x2595: [(7, 0, 8, 8)], 0x2596: [(0, 0, 4, 4)], 0x2597: [(4, 0, 8, 4)], 0x2598: [(0, 4, 4, 8)],
          0x2599: [(0, 0, 4, 8), (4, 0, 8, 4)], 0x259A: [(0, 4, 4, 8), (4, 0, 8, 4)],
          0x259B: [(0, 0, 4, 8), (4, 4, 8, 8)], 0x259C: [(0, 4, 8, 8), (4, 0, 8, 4)],
          0x259D: [(4, 4, 8, 8)], 0x259E: [(4, 4, 8, 8), (0, 0, 4, 4)], 0x259F: [(4, 0, 8, 8), (0, 0, 4, 4)]}
BLOCKS.update({0x2580 + i: [(0, 0, 8, i)] for i in range(1, 8)})
BLOCKS.update({0x2590 - i: [(0, 0, i, 8)] for i in range(1, 8)})
SHADES = {0x2591: 4, 0x2592: 2, 0x2593: 4}      # one pixel in four, every other, three in four

GRID = [*range(0x2500, 0x25A0)]
ALL = sorted({*map(ord, DRAWN), *GRID})


# --- box drawing on a grid of w x h, as rectangles (x0, y0, x1, y1) from the top left ---

def grid_rects(u, w, h, thin, square=True):
    """Rectangles of a box drawing or block character; None if it is not made of them."""
    if u in BLOCKS:
        edge = lambda v, size: round(v * size / 8)
        return [(edge(a, w), h - edge(d, h), edge(c, w), h - edge(b, h)) for a, b, c, d in BLOCKS[u]]
    heavy = max(thin + 1, thin * 2)
    size = {1: thin, 2: heavy}
    cx, cy = (w - thin) // 2, (h - thin) // 2   # the light line's left and top edge

    def band(origin, weight):
        o = origin - (size[weight] - thin) // 2
        return o, o + size[weight]
    if u in DASHED:
        n, upright, weight = DASHED[u]
        lo, hi = band(cx if upright else cy, weight)
        out = []
        for i in range(n):
            size_ = h if upright else w
            a, b = round(i * size_ / n), round((i + 1) * size_ / n)
            gap = max(1, round((b - a) * .3))
            out.append((lo, a, hi, max(a + 1, b - gap)) if upright else (a, lo, max(a + 1, b - gap), hi))
        return out
    if u not in ARMS:
        return None
    left, up, right, down = ARMS[u]
    off = max(thin + 1, round(thin * 2)) if w < 24 else thin * 2
    if w <= 7:
        off = 2
    side, flat = max(up, down), max(left, right)
    out = []
    # The span that a crossing line covers, where the arms must meet.
    vx = (cx - off // 2, cx - off // 2 + off + thin) if side == 3 else band(cx, side) if side else (cx, cx + thin)
    vy = (cy - off // 2, cy - off // 2 + off + thin) if flat == 3 else band(cy, flat) if flat else (cy, cy + thin)

    def arm(weight, across, along, length, towards_start, other_start, other_end, crossing):
        """One arm as strips: (across0, across1, along0, along1)."""
        if weight == 3:
            a = across - off // 2
            for near, (p, other) in enumerate(((a, other_start), (a + off, other_end))):
                # Each strip of a double line stops at the strip it turns into.
                if towards_start:
                    end = along[1] if not other or crossing != 3 else along[0] + thin
                    yield p, p + thin, 0, end
                else:
                    start = along[0] if not other or crossing != 3 else along[1] - thin
                    yield p, p + thin, start, length
        else:
            lo, hi = band(across, weight)
            yield (lo, hi, 0, along[1]) if towards_start else (lo, hi, along[0], length)
    if left:
        out += [(a, p, b, q) for p, q, a, b in arm(left, cy, vx, w, True, up, down, side)]
    if right:
        out += [(a, p, b, q) for p, q, a, b in arm(right, cy, vx, w, False, up, down, side)]
    if up:
        out += [(p, a, q, b) for p, q, a, b in arm(up, cx, vy, h, True, left, right, flat)]
    if down:
        out += [(p, a, q, b) for p, q, a, b in arm(down, cx, vy, h, False, left, right, flat)]
    # A light line that only touches a double one must not run between its two strips.
    if side == 3 and flat == 1 and up and down:
        gap = (cx - off // 2 + thin, cx - off // 2 + off)
        out = [r for r in out if r[1] != cy or r[3] != cy + thin]
        if left:
            out.append((0, cy, gap[0], cy + thin))
        if right:
            out.append((gap[1], cy, w, cy + thin))
        if left and right:
            out.append((gap[0], cy, gap[1], cy + thin))
    if flat == 3 and side == 1 and left and right:
        gap = (cy - off // 2 + thin, cy - off // 2 + off)
        out = [r for r in out if r[0] != cx or r[2] != cx + thin]
        if up:
            out.append((cx, 0, cx + thin, gap[0]))
        if down:
            out.append((cx, gap[1], cx + thin, h))
        if up and down:
            out.append((cx, gap[0], cx + thin, gap[1]))
    return out


def grid_pixels(u, w, h, thin):
    """Pixels (x, y from the top) of a box drawing or block character."""
    if u in SHADES:
        test = {0x2591: lambda x, y: y % 2 == 0 and (x + y) % 4 == 0 if w > 5 else (x + 2 * y) % 4 == 0,
                0x2592: lambda x, y: (x + y) % 2 == 0,
                0x2593: lambda x, y: not (y % 2 == 0 and (x + y) % 4 == 0)}[u]
        return {(x, y) for x in range(w) for y in range(h) if test(x, y)}
    rects = grid_rects(u, w, h, thin)
    if rects is not None:
        return {(x, y) for a, b, c, d in rects for x in range(max(a, 0), min(c, w)) for y in range(max(b, 0), min(d, h))}
    cx, cy = (w - thin) // 2, (h - thin) // 2
    line = set()
    if u in ROUND:
        left, up, right, down = ROUND[u]
        r = min(cx, cy, w - 1 - cx)
        ex, ey = (cx + r if right else cx - r), (cy + r if down else cy - r)
        line |= set(walk(curve((cx, ey), "v", (ex, cy))))
        line |= {(cx, y) for y in (range(ey, h) if down else range(0, ey + 1))}
        line |= {(x, cy) for x in (range(ex, w) if right else range(0, ex + 1))}
    for s in SLOPES.get(u, ""):
        a, b = ((0, h - thin), (w - thin, 0)) if s == "/" else ((0, 0), (w - thin, h - thin))
        line |= set(walk(curve(a, "-", b)))
    return {(x + i, y + j) for x, y in line for i in range(thin) for j in range(thin) if 0 <= x + i < w and 0 <= y + j < h}


# --- everything else with a pen ---------------------------------------------

class SymbolPen(LinePen):
    """The pen of the letters, never slanted, with filled shapes."""

    def __init__(self, bold=False):
        super().__init__(" Bold" if bold else "", {})

    def set_strike(self, ppem, cell, roof):
        self.set_size(ppem)
        self.cell, self.highest = cell, roof - (2 if self.bold else 1)

    def symbol(self, char):
        """Pixels (x, y up from the baseline)."""
        plain, solid = [], set()
        for part in DRAWN[char].split(";"):
            part = part.strip()
            if part[0] == "#":
                solid |= self.polygon([tuple(map(float, p.split(","))) for p in part[1:].split()])
            elif part[0] in "@o":
                solid |= self.disc(*map(float, part[1:].split(",")), part[0] == "o")
            else:
                plain.append(part)
        ink = self.part(";".join(plain)) if plain else set()
        return {(x, y) for x, y in ink | solid if 0 <= x < self.cell}

    def polygon(self, points):
        pts = [(self.x(x), self.y(y)) for x, y in points]
        ink = set()
        for a, b in zip(pts, pts[1:] + pts[:1]):
            ink |= set(walk(curve(a, "-", b)))
        for y in range(min(q for _, q in pts), max(q for _, q in pts) + 1):
            xs = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y) != (y1 <= y):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                ink |= {(x, y) for x in range(math.ceil(a), math.floor(b) + 1)}
        return ink

    def disc(self, x, y, r, hollow):
        span = self.cell
        size = max(2, round(2 * r * span / 100))
        if x == 50:
            size += (size - span) % 2           # exactly in the middle
        left = round(x * span / 100 - size / 2 + (.01 if x < 50 else -.01))
        left = max(0, min(left, span - size))
        low = round(y * self.ppem / 200 - size / 2)
        c = (size - 1) / 2
        full = lambda n: {(i, j) for i in range(size) for j in range(size)
                          if (i - c) ** 2 + (j - c) ** 2 <= n * n + .25}
        ink = full(size / 2 - .1 if size > 3 else size)
        if hollow:
            pen = 2 if self.bold and size > 5 else 1
            for _ in range(pen):
                inner = {(i, j) for i, j in ink if {(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)} <= ink}
                ink, hole = ink, inner
                if pen == 2 and _ == 0:
                    first = inner
            if pen == 2:
                hole = {(i, j) for i, j in first if {(i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)} <= first}
            ink = ink - hole
        return {(left + i, low + j) for i, j in ink}


# --- outlines ---------------------------------------------------------------

UNIT = 10.24


def path_of(polylines, closed=False):
    p = Path()
    pen = p.getPen(glyphSet=None)
    for line in polylines:
        pen.moveTo(line[0])
        for q in line[1:]:
            pen.lineTo(q)
        pen.closePath() if closed or line[0] == line[-1] else pen.endPath()
    return p


def joined(paths):
    out = Path()
    for p in paths:
        out = op(out, p, PathOp.UNION, fix_winding=True)
    out.simplify(fix_winding=True, clockwise=True)
    out.convertConicsToQuads()
    return out


def rectangle(x0, y0, x1, y1):
    return path_of([[(x0, y0), (x0, y1), (x1, y1), (x1, y0)]], True)


def curves(a, how, b):
    """A quarter ellipse or a bend as one cubic or quadratic."""
    if how == "-":
        return [b]
    if isinstance(how, tuple):
        return [how, b]
    k = .5523
    if how == "h":
        return [(a[0] + (b[0] - a[0]) * k, a[1]), (b[0], b[1] + (a[1] - b[1]) * k), b]
    return [(a[0], a[1] + (b[1] - a[1]) * k), (b[0] + (a[0] - b[0]) * k, b[1]), b]


def outline(u, bold=False):
    """The character as a path, 2048 units per em."""
    cell, high, low, line = 1024, 1792, -256, 100 if bold else 64
    char = chr(u)
    if u in GRID and u not in map(ord, DRAWN):
        if u in SHADES:
            n = {0x2591: .25, 0x2592: .5, 0x2593: .75}[u]
            step, side = 128, 128 * math.sqrt(n)
            rects = [rectangle(x * step, low + y * step, x * step + side, low + y * step + side)
                     for x in range(8) for y in range(16)]
            out = Path()
            pen = out.getPen(glyphSet=None)
            for r in rects:
                r.draw(pen)
            return out
        rects = grid_rects(u, cell, high - low, line)
        if rects is not None:
            return joined(rectangle(a, high - d, c, high - b) for a, b, c, d in rects)
        parts = []
        if u in ROUND:
            left, up, right, down = ROUND[u]
            cx, cy, r = 512, 768, 420
            ex, ey = cx + (r if right else -r), cy + (r if up else -r)
            p = Path()
            pen = p.getPen(glyphSet=None)
            pen.moveTo((cx, high if up else low))
            pen.lineTo((cx, ey))
            pen.curveTo(*curves((cx, ey), "v", (ex, cy)))
            pen.lineTo((cell if right else 0, cy))
            pen.endPath()
            p.stroke(line, LineCap.BUTT_CAP, LineJoin.MITER_JOIN, 4)
            p.convertConicsToQuads()
            parts.append(p)
        for s in SLOPES.get(u, ""):
            p = path_of([[(0, low), (cell, high)] if s == "/" else [(0, high), (cell, low)]])
            p.stroke(line, LineCap.SQUARE_CAP, LineJoin.MITER_JOIN, 4)
            p.convertConicsToQuads()
            parts.append(op(p, rectangle(0, low, cell, high), PathOp.INTERSECTION, fix_winding=True))
        return joined(parts)

    margin = line / 2
    X = lambda v: margin + v * (cell - line) / 100
    Y = lambda v: min(max(v * UNIT, low + margin), high - margin)
    parts = []
    for part in DRAWN[char].split(";"):
        part = part.strip()
        if part[0] == "#":
            parts.append(path_of([[(X(x), Y(y)) for x, y in (map(float, p.split(",")) for p in part[1:].split())]], True))
            continue
        if part[0] in "@o*":
            n = [float(v) for v in part[1:].split(",")]
            r = (n[2] if len(n) > 2 else 8) * UNIT + (0 if part[0] == "@" else 0)
            r += (18 if bold and part[0] == "*" else 0)
            x, y = X(n[0]), Y(n[1])
            if part[0] == "o":
                r -= line / 2
            p = Path()
            pen = p.getPen(glyphSet=None)
            pen.moveTo((x, y + r))
            at = (x, y + r)
            for how, b in (("h", (x + r, y)), ("v", (x, y - r)), ("h", (x - r, y)), ("v", (x, y + r))):
                pen.curveTo(*curves(at, how, b))
                at = b
            pen.closePath()
            if part[0] == "o":
                p.stroke(line, LineCap.BUTT_CAP, LineJoin.ROUND_JOIN, 4)
                p.convertConicsToQuads()
            parts.append(p)
            continue
        p = Path()
        pen = p.getPen(glyphSet=None)
        if part[0] in "=<>":
            n = [float(v) for v in part[1:].split(",")]
            reach = n[2] if len(n) > 2 else 14
            a, b = (n[0] - reach if part[0] != ">" else n[0]), (n[0] + reach if part[0] != "<" else n[0])
            pen.moveTo((X(max(a, 0)), Y(n[1])))
            pen.lineTo((X(min(b, 100)), Y(n[1])))
            pen.endPath()
        else:
            at, how, first = None, None, None
            for w in part.split():
                if w in "-hv":
                    how = w
                elif w.startswith("q:"):
                    x, y = map(float, w[2:].split(","))
                    how = (X(x), Y(y))
                else:
                    x, y = map(float, w.split(","))
                    q = X(x), Y(y)
                    if at is None:
                        pen.moveTo(q)
                        first = q
                    else:
                        c = curves(at, how, q)
                        pen.lineTo(q) if len(c) == 1 else pen.qCurveTo(*c) if len(c) == 2 else pen.curveTo(*c)
                    at = q
            pen.closePath() if at == first else pen.endPath()
        p.stroke(line, LineCap.BUTT_CAP if char in "―" else LineCap.ROUND_CAP, LineJoin.MITER_JOIN, 4)
        p.convertConicsToQuads()
        parts.append(p)
    return op(joined(parts), rectangle(0, low, cell, high), PathOp.INTERSECTION, fix_winding=True)
