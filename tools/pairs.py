"""Line up paired characters in the pixel sizes: ( ) [ ] { } < > « » ‹ › and quotes.

The closing character of a pair becomes the exact mirror image of the opening
one, around the middle of the letters, so "[1]" has the same gap on both sides.
Running it again changes nothing.

Usage: python3 tools/pairs.py "Open Mincho Mono Pixel.ttf"   (from the repository
root; updates the .ttf and .ttc in place, bitmaps only). All other fonts take their
bitmaps from that one, so then run build_styles.py, build_smooth.py and
build_smooth_styles.py, in that order.
"""
import sys

from fontTools.ttLib import TTFont

NOTICE = (" Changed again 2026-12-31 (version 1.004): brackets, braces, guillemets and straight "
          "quotes repositioned at some sizes, so that pairs line up.")
MIRROR = ["()", "[]", "{}", "<>", "\u00ab\u00bb", "\u2039\u203a"]

# (opening character, sizes): (first column of its ink, middle)
# The middle is the first plus the last inked column of a centred character.
PLACE = {
    ("[", (11, 12)): (1, 4),
    ("[", (13, 14)): (1, 6),
    ("(", (19, 20, 21, 22)): (3, 9),
    ("\u00ab", (13, 14)): (1, 6),
}
# Straight quotes: first column of the ink.
QUOTES = {
    ('"', (13, 14)): 1,
    ('"', (19, 20, 21, 22)): 2,
    ("'", (19, 20, 21, 22)): 3,
}


class Bitmap:
    """One glyph of one strike as rows of 0 and 1."""

    def __init__(self, font, strike, data, ch):
        name = font.getBestCmap()[ord(ch)]
        table = next(t for t in strike.indexSubTables if name in t.names)
        self.glyph, self.w, h = data[name], table.metrics.width, table.metrics.height
        bits = "".join(f"{b:08b}" for b in self.glyph.imageData)
        self.rows = [[int(b) for b in bits[y * self.w:(y + 1) * self.w]] for y in range(h)]

    def span(self):
        cols = [x for r in self.rows for x, b in enumerate(r) if b]
        return min(cols), max(cols)

    def write(self, rows):
        bits = "".join(str(b) for r in rows for b in r)
        bits += "0" * (-len(bits) % 8)
        self.rows = rows
        self.glyph.imageData = int(bits, 2).to_bytes(len(bits) // 8, "big")

    def remap(self, where):
        """The same rows with column x moved to where(x)."""
        out = [[0] * self.w for _ in self.rows]
        for y, r in enumerate(self.rows):
            for x, b in enumerate(r):
                if b:
                    n = where(x)
                    assert 0 <= n < self.w, "ink outside the cell"
                    out[y][n] = 1
        return out


def lookup(table, ch, ppem):
    return next((v for (c, sizes), v in table.items() if c == ch and ppem in sizes), None)


def align_pairs(font):
    """Fix the bitmaps in place. Returns [(size, characters)] that changed."""
    changed = []
    for strike, data in zip(font["EBLC"].strikes, font["EBDT"].strikeData):
        ppem = strike.bitmapSizeTable.ppemY
        for left, right in MIRROR:
            a, b = (Bitmap(font, strike, data, c) for c in (left, right))
            before = a.rows, b.rows
            place = lookup(PLACE, left, ppem)
            if place:
                first, middle = place
                a.write(a.remap(lambda x, d=first - a.span()[0]: x + d))
            else:
                total = sum(a.span()) + sum(b.span())
                assert total % 2 == 0, (ppem, left)
                middle = total // 2
            b.write(a.remap(lambda x, m=middle: m - x))
            if (a.rows, b.rows) != before:
                changed.append((ppem, left + right))
        for ch in "\"'":
            first = lookup(QUOTES, ch, ppem)
            if first is not None:
                q = Bitmap(font, strike, data, ch)
                d = first - q.span()[0]
                if d:
                    q.write(q.remap(lambda x, d=d: x + d))
                    changed.append((ppem, ch))
    return changed


if __name__ == "__main__":
    from kana import save_both
    for path in sys.argv[1:]:
        f = TTFont(path)
        changed = align_pairs(f)
        print(path, changed)
        if changed:
            for n in f["name"].names:
                if n.nameID == 10:
                    n.string = n.toUnicode() + NOTICE
            save_both(f, path)
