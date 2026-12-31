# Open Mincho Mono

A monospaced serif font made as an openly licensed stand-in for MS Mincho in English and Slovak text and code. Like MS Mincho, it is a crisp one-pixel-stroke pixel font at small sizes and has smooth outlines at large ones. It has a real backslash, and its symbols are all one cell wide.

## Download

| Font | Up to 22 px | Above 22 px | Files |
|---|---|---|---|
| **Open Mincho Mono** | Pixel | Smooth, like MS Mincho | [.ttf](Open%20Mincho%20Mono.ttf) or [.ttc](Open%20Mincho%20Mono.ttc) |
| **Open Mincho Mono Crisp** | Pixel | Hard-edged pixels, drawn for each size up to 128 px | [.ttf](Open%20Mincho%20Mono%20Crisp.ttf) or [.ttc](Open%20Mincho%20Mono%20Crisp.ttc) |
| **Open Mincho Mono Pixel** | Pixel | Strokes exactly one pixel wide at each size up to 128 px | [.ttf](Open%20Mincho%20Mono%20Pixel.ttf) or [.ttc](Open%20Mincho%20Mono%20Pixel.ttc) |

The `.ttf` and `.ttc` of a font contain the same thing, so install only one. The three fonts have different names and can be installed together. Open Mincho Mono Crisp was called Open Mincho Mono up to version 1.001 and Open Mincho Mono Pixel up to 1.005, so remove those versions first. The current Open Mincho Mono Pixel is a new font that starts at version 2.000.

## No part of this font comes from MS Mincho

**Open Mincho Mono, Open Mincho Mono Crisp and Open Mincho Mono Pixel contain no glyphs, bitmaps, outlines or any other data from the original MS Mincho.** Copying from or modifying MS Mincho would be against its licence and terms of use, so it was used only for visual comparison. No MS Mincho font file, original or modified, is in this repository.

The letterforms come from the open fonts in [`derivedFrom`](derivedFrom), and the remaining characters were redrawn or adjusted for this font. A few simple characters, such as `I` and `x`, look identical to MS Mincho at some small sizes because a small pixel grid leaves few other ways to draw them.

This project is not affiliated with or endorsed by Microsoft. "MS Mincho" is a Microsoft trademark, used here only to describe the comparison.

## Comparison

The original MS Mincho and the three Open Mincho Mono fonts at the same sizes, all in regular style. Up to 22 px, all three Open Mincho fonts use the same pixels. Above that, MS Mincho and Open Mincho Mono are smooth, the Crisp font keeps its hard edges, and the Pixel font keeps its strokes one pixel wide. MS Mincho shows `¥` for a backslash, makes some symbols two cells wide, and has no pixel version of `€`, so that sign is smooth at every size.

<img src="comparison.png" width="1104" alt="Original MS Mincho, Open Mincho Mono, Open Mincho Mono Crisp and Open Mincho Mono Pixel side by side at 11, 12, 14, 16, 18, 20, 22, 24, 32 and 48 pixels">

## Bold and italic

All three fonts also come in three more styles. Install them next to the regular font, and apps will use them for bold and italic text. As with the regular fonts, install either the `.ttf` or the `.ttc` of a style, not both.

| Style | Open Mincho Mono | Open Mincho Mono Crisp | Open Mincho Mono Pixel |
|---|---|---|---|
| **Bold** | [.ttf](Open%20Mincho%20Mono%20Bold.ttf) or [.ttc](Open%20Mincho%20Mono%20Bold.ttc) | [.ttf](Open%20Mincho%20Mono%20Crisp%20Bold.ttf) or [.ttc](Open%20Mincho%20Mono%20Crisp%20Bold.ttc) | [.ttf](Open%20Mincho%20Mono%20Pixel%20Bold.ttf) or [.ttc](Open%20Mincho%20Mono%20Pixel%20Bold.ttc) |
| **Italic** | [.ttf](Open%20Mincho%20Mono%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Italic.ttc) | [.ttf](Open%20Mincho%20Mono%20Crisp%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Crisp%20Italic.ttc) | [.ttf](Open%20Mincho%20Mono%20Pixel%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Pixel%20Italic.ttc) |
| **Bold Italic** | [.ttf](Open%20Mincho%20Mono%20Bold%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Bold%20Italic.ttc) | [.ttf](Open%20Mincho%20Mono%20Crisp%20Bold%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Crisp%20Bold%20Italic.ttc) | [.ttf](Open%20Mincho%20Mono%20Pixel%20Bold%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Pixel%20Bold%20Italic.ttc) |

Every style has the same characters, letter width and line height as its regular font. Bold has thicker vertical strokes: two pixels wide in the pixel sizes. Above 22 px, all bold strokes of the Pixel font are two pixels wide, except in a few crowded letters at the smallest of those sizes. Italic is a slanted version of the regular letters, so it can reach slightly into the next cell, and some terminals may cut that off.

There are also comparisons of the styles [from 11 to 22 px](comparison-styles.png), and at large sizes for [Open Mincho Mono](comparison-smooth-styles.png), which is smooth, and for [Open Mincho Mono Crisp](comparison-large-pixels.png) and [Open Mincho Mono Pixel](comparison-one-pixel.png), which are not.

To rebuild everything, run [`tools/build_styles.py`](tools/build_styles.py), [`tools/build_smooth.py`](tools/build_smooth.py), [`tools/build_smooth_styles.py`](tools/build_smooth_styles.py), [`tools/build_large_pixels.py`](tools/build_large_pixels.py) and [`tools/build_one_pixel.py`](tools/build_one_pixel.py), in this order. The last two add the sizes above 22 px to the Crisp fonts and make the Pixel fonts from them. These fonts are 12 to 15 MB each because every size is stored.

## Using it

- **Small sizes:** 11 to 22 px are pixel-sharp in all three fonts. The 10 px size is sans-serif.
- **Large sizes:** Open Mincho Mono is smooth from 23 px up. Open Mincho Mono Crisp has its own bitmaps for every size from 23 to 128 px, so one drawn pixel is always one screen pixel and edges are never smoothed. That is up to 96 pt at 100% display scaling. Open Mincho Mono Pixel covers the same sizes with strokes one pixel wide, so it looks lighter the larger it gets. Its dots are two pixels wide, or three in bold. Above 128 px, both use the smooth outlines.
- **Languages:** English, Slovak, Czech and most Western European languages. All styles of the three fonts also have Japanese hiragana and katakana, two cells wide, because Windows only uses the pixel sizes of fonts that have them. Kana are always upright and in regular weight. There are no kanji.
- **Smoothing:** some apps ignore the pixel sizes built into fonts. There, all three fonts look smooth at all sizes, unless smoothing is turned off in the app.

## Found a problem?

**If you notice any issues where Open Mincho doesn't properly adhere to your use-case inspired by the original Mincho font, please [open an issue](https://github.com/iairu/PatchedMincho/issues). This is an independent font, not affiliated with or endorsed by Microsoft. Please don't attach MS Mincho font files or characters copied from them.**

## What it is derived from

The unmodified source fonts are in [`derivedFrom`](derivedFrom).

| Size | Source | Licence | Obtained from |
|---|---|---|---|
| 11-14 px, and the smooth outlines above 22 px | [AR PL UMing](derivedFrom/uming) 0.2.20080216.2 | [Arphic Public License](derivedFrom/uming/license/english/ARPHICPL.TXT) | [Debian](https://deb.debian.org/debian/pool/main/f/fonts-arphic-uming/) |
| 15-16 px | [uni16m](derivedFrom/uni16m) 1.1 | [Unlicense](derivedFrom/uni16m/LICENSE), and [Sony's permission notice](derivedFrom/uni16m/LICENSE-Sony-8x16.txt) for its Latin letters | [bluebat/uni16m](https://github.com/bluebat/uni16m) |
| 17-18 px | [Ayu 18](derivedFrom/ayu) 1.7a | [Public domain](derivedFrom/ayu/README.txt) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-ayu/) |
| 19-22 px | [Kappa 20](derivedFrom/kappa20) 0.396, some symbols from [Ayu 20](derivedFrom/ayu) | [Public domain](derivedFrom/kappa20/README) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-kappa20/) |
| 10 px and some symbols | [misc-fixed](derivedFrom/misc-fixed) | [Public domain](derivedFrom/misc-fixed/COPYING) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-base/) |

**Kana:** the outlines and the 11-17 px sizes come from UMing, 18-19 px from Ayu 18, and 20-22 px from Kappa 20. At 10 px there are no kana bitmaps, so their outlines are used. Above 22 px, the Crisp font draws kana from the outlines, and the Pixel font thins them to one-pixel lines.

**Changes made on 2026-12-31:** the sources were combined into one monospaced pixel font, now called Open Mincho Mono Crisp. Accented letters, quotes, the euro sign, dashes, the ellipsis and the tilde were redrawn or repositioned. For Open Mincho Mono 2.000, UMing's Latin outlines were made 10% taller, moved to the baseline and given wider vertical strokes. Slashes, brackets, dashes, quotes and some other symbols were redrawn, thinned or repositioned. For versions 1.004 and 2.002, brackets, braces, guillemets and straight quotes were repositioned at some sizes, so that pairs line up. For version 1.005 of the Crisp font, the outlines were replaced by those of Open Mincho Mono, and the sizes from 23 to 128 px were drawn from them. For Open Mincho Mono Pixel 2.000, the sizes from 23 to 128 px were drawn anew with one-pixel strokes ([`tools/strokes.py`](tools/strokes.py)), and the rest was kept from the Crisp font. The same notices are inside the font files.

[`tools/pairs.py`](tools/pairs.py) lines up the pairs in the Crisp font's bitmaps. Run it before the other build scripts if you change that font.

To rebuild Open Mincho Mono from the Crisp font and UMing, run [`tools/build_smooth.py`](tools/build_smooth.py).

## Licence

All three fonts are under the [Arphic Public License](ARPHICPL.TXT). You may use, change and share it. If you share it, include `ARPHICPL.TXT` unaltered. If you change it, note in the font how and when, and keep it under the same licence.

The Latin letters at 15 and 16 px are based on a font that is Copyright 1989 by Sony Corp., so keep [Sony's permission notice](SONYPNTC.txt) with copies too. [`LICENSE`](LICENSE) contains both texts.

The fonts in `derivedFrom` keep their own licences, linked in the table above.
