# Open Mincho Mono

A crisp, monospaced pixel font with one-pixel serif strokes, made as an openly licensed stand-in for MS Mincho in English and Slovak text and code. It has a real backslash, and its symbols are all one cell wide.

**Download:** [Open Mincho Mono.ttf](Open%20Mincho%20Mono.ttf) or [Open Mincho Mono.ttc](Open%20Mincho%20Mono.ttc). Both contain the same single font, so install only one.

## No part of this font comes from MS Mincho

**Open Mincho Mono contains no glyphs, bitmaps, outlines or any other data from the original MS Mincho.** Copying from or modifying MS Mincho would be against its licence and terms of use, so it was used only for visual comparison. No MS Mincho font file, original or modified, is in this repository.

The letterforms come from the open fonts in [`derivedFrom`](derivedFrom), and the remaining characters were redrawn or adjusted for this font. A few simple characters, such as `I` and `x`, look identical to MS Mincho at some sizes because a small pixel grid leaves few other ways to draw them.

This project is not affiliated with or endorsed by Microsoft. "MS Mincho" is a Microsoft trademark, used here only to describe the comparison.

## Comparison

Both fonts at the same sizes. The original MS Mincho on the left shows `¥` for a backslash and makes several symbols two cells wide.

<img src="comparison.png" width="920" alt="Original MS Mincho on the left and Open Mincho Mono on the right, at 11, 12, 14, 16, 18, 20 and 22 pixels">

## Using it

- **Sizes:** 11 to 22 px are the best sizes. It is also sharp at 32 and 48 px. The 10 px size is sans-serif.
- **Languages:** English, Slovak, Czech and most Western European languages. There are no Japanese characters.
- **Smoothing:** some apps ignore pixel fonts and smooth all text. The font has not been tested on Windows yet.

## What it is derived from

The unmodified source fonts are in [`derivedFrom`](derivedFrom).

| Size | Source | Licence | Obtained from |
|---|---|---|---|
| 11-14 px | [AR PL UMing](derivedFrom/uming) 0.2.20080216.2 | [Arphic Public License](derivedFrom/uming/license/english/ARPHICPL.TXT) | [Debian](https://deb.debian.org/debian/pool/main/f/fonts-arphic-uming/) |
| 15-16 px | [uni16m](derivedFrom/uni16m) 1.1 | [Unlicense](derivedFrom/uni16m/LICENSE), and [Sony's permission notice](derivedFrom/uni16m/LICENSE-Sony-8x16.txt) for its Latin letters | [bluebat/uni16m](https://github.com/bluebat/uni16m) |
| 17-18 px | [Ayu 18](derivedFrom/ayu) 1.7a | [Public domain](derivedFrom/ayu/README.txt) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-ayu/) |
| 19-22 px | [Kappa 20](derivedFrom/kappa20) 0.396, some symbols from [Ayu 20](derivedFrom/ayu) | [Public domain](derivedFrom/kappa20/README) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-kappa20/) |
| 10 px and some symbols | [misc-fixed](derivedFrom/misc-fixed) | [Public domain](derivedFrom/misc-fixed/COPYING) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-base/) |

**Changes made on 2026-12-31:** the sources were combined into one monospaced font. Accented letters, quotes, the euro sign, dashes, the ellipsis and the tilde were redrawn or repositioned. The same notice is inside the font file.

## Licence

Open Mincho Mono is under the [Arphic Public License](ARPHICPL.TXT). You may use, change and share it. If you share it, include `ARPHICPL.TXT` unaltered. If you change it, note in the font how and when, and keep it under the same licence.

The Latin letters at 15 and 16 px are based on a font that is Copyright 1989 by Sony Corp., so keep [Sony's permission notice](SONYPNTC.txt) with copies too. [`LICENSE`](LICENSE) contains both texts.

The fonts in `derivedFrom` keep their own licences, linked in the table above.
