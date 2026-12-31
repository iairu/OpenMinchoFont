# Open Mincho Mono

A monospaced serif font made as an openly licensed stand-in for MS Mincho in text and code. Since version 3 it covers European languages in Latin and Cyrillic letters, Vietnamese, Hindi, Japanese, Korean, and simplified and traditional Chinese. Like MS Mincho, it is a crisp one-pixel-stroke pixel font at small sizes and has smooth outlines at large ones. It has a real backslash, and its symbols are all one cell wide.

## Download

| Font | Up to 22 px | Above 22 px | Files |
|---|---|---|---|
| **Open Mincho Mono** | Pixel | Smooth, like MS Mincho | [.ttf](Open%20Mincho%20Mono.ttf) or [.ttc](Open%20Mincho%20Mono.ttc) |
| **Open Mincho Mono Crisp** | Pixel | Hard-edged pixels, drawn for each size up to 128 px | [.ttf](Open%20Mincho%20Mono%20Crisp.ttf) or [.ttc](Open%20Mincho%20Mono%20Crisp.ttc) |
| **Open Mincho Mono Pixel** | Pixel | Strokes exactly one pixel wide at each size up to 128 px | [.ttf](Open%20Mincho%20Mono%20Pixel.ttf) or [.ttc](Open%20Mincho%20Mono%20Pixel.ttc) |

The `.ttf` and `.ttc` of a font contain the same thing, so install only one. The three fonts have different names and can be installed together. Open Mincho Mono Crisp was called Open Mincho Mono up to version 1.001 and Open Mincho Mono Pixel up to 1.005, so remove those versions first. If you have any older version installed, remove it before you install this one. All twelve fonts are now version 3.000.

## No part of this font comes from MS Mincho

**Open Mincho Mono, Open Mincho Mono Crisp and Open Mincho Mono Pixel contain no glyphs, bitmaps, outlines or any other data from the original MS Mincho.** Copying from or modifying MS Mincho would be against its licence and terms of use, so it was used only for visual comparison. No MS Mincho font file, original or modified, is in this repository.

The letterforms come from the open fonts in [`derivedFrom`](derivedFrom), and the remaining characters were redrawn or adjusted for this font. A few simple characters, such as `I` and `x`, look identical to MS Mincho at some small sizes because a small pixel grid leaves few other ways to draw them.

This project is not affiliated with or endorsed by Microsoft. "MS Mincho" is a Microsoft trademark, used here only to describe the comparison.

## Comparison

The original MS Mincho and the three Open Mincho Mono fonts at the same sizes, all in regular style. Up to 22 px, all three Open Mincho fonts use the same pixels. Above that, MS Mincho and Open Mincho Mono are smooth, the Crisp font keeps its hard edges, and the Pixel font keeps its strokes one pixel wide. MS Mincho shows `¥` for a backslash, makes some symbols two cells wide, and has no pixel version of `€`, so that sign is smooth at every size.

<img src="comparison.png" width="1104" alt="Original MS Mincho, Open Mincho Mono, Open Mincho Mono Crisp and Open Mincho Mono Pixel side by side at 11, 12, 14, 16, 18, 20, 22, 24, 32 and 48 pixels">

## Many languages

The same test text in the original MS Mincho and in Open Mincho Mono. Grey boxes are characters that MS Mincho does not have.

<img src="comparison-languages.png" width="1300" alt="Text in many languages in the original MS Mincho and in Open Mincho Mono at 12, 16, 20 and 32 pixels">

All twelve fonts with the same text, next to the original MS Mincho. MS Mincho has no bold or italic, so it is shown in its one style only.

<img src="comparison-all-styles.png" width="1280" alt="The original MS Mincho and all twelve Open Mincho Mono fonts with text in many languages at 16 and 32 pixels">

A third picture shows [the original MS Mincho and the Pixel font at larger sizes](comparison-pixel-languages.png).

- **Width:** Latin and Cyrillic letters and all symbols are one cell wide. Chinese characters, kana and Hangul are two cells wide. Halfwidth katakana are one cell wide. Hindi letters take one cell where they fit and two where they do not, and joined forms take as many as their parts need.
- **Pixel sizes:** the letters of European languages and Vietnamese, and the symbols, follow the table above at every size. Hindi, Chinese characters, Hangul and halfwidth katakana are pixel-sharp from 11 to 22 px (Hindi also at 10 px). Above that, **the Pixel font draws them with one-pixel strokes** (two in bold), like its letters, while **the Crisp font shows them smooth**.
- **How the Pixel font does it:** storing some 39,000 characters for every size up to 128 px would take gigabytes. So the Pixel font stores those from 24 to 33 px, and for the other sizes it has the middle lines of the strokes, with instructions inside the font that make each stroke exactly one pixel wide. An app that ignores such instructions, as macOS does, shows thin strokes with soft edges instead.
- **Chinese and Japanese shapes:** characters that both languages use have their Japanese shapes. Programs that know that a text is Chinese, such as browsers, get the Chinese shapes from the same font.
- **Bold and italic:** all scripts are bolder in the bold styles. Since version 3 this includes kana, which used to stay regular. In the italic styles only Latin and Cyrillic letters are slanted, as is usual for the other scripts.

## Supported languages

All twelve fonts have exactly the same characters, so every font supports all of these languages.

| Script | Languages |
| --- | --- |
| Latin | Afrikaans, Albanian (Gheg and Tosk), Basque, Bosnian, Catalan, Croatian, Czech, Danish, Dutch, English, Estonian, Faroese, Filipino, Finnish, French, Galician, German, Hungarian, Icelandic, Indonesian, Irish, Italian, Latvian, Lithuanian, Luxembourgish, Malay, Maltese, Montenegrin, Norwegian, Polish, Portuguese, Romanian, Serbian, Slovak, Slovenian, Somali, Spanish, Swahili, Swedish, Turkish, Vietnamese, Welsh, Xhosa, Zulu, and the others in the list below |
| Cyrillic | Abaza, Belarusian, Bulgarian, Crimean Tatar, Erzya, Karachay-Balkar, Kumyk, Macedonian, Moksha, Nogai, Russian, Rusyn, Serbian, Ukrainian |
| Devanagari | Hindi |
| Chinese characters | Chinese, simplified and traditional: all Chinese characters of the GB 2312 and Big5 standards |
| Kanji and kana | Japanese: all kanji and kana of the JIS X 0208 and JIS X 0212 standards |
| Hangul | Korean: all 11,172 modern syllables |

<details>
<summary>All 220 languages in the Latin alphabet</summary>

Acheron, Acholi, Afar, Afrikaans, Ainu, Alekano, Aleut, Algonquin, Amis, Anaang, Andaandi, Anuta, Aragonese, Arbëreshë Albanian, Aromanian, Arutani, Basque, Batak Dairi, Batak Karo, Batak Mandailing, Batak Simalungun, Batak Toba, Bemba, Bena, Bikol, Bislama, Borana-Arsi-Guji Oromo, Bosnian, Breton, Catalan, Cebuano, Central Aymara, Central Kurdish (Latin alphabet), Chamorro, Chavacano, Chiga, Cimbrian, Cofán, Cook Islands Māori, Cornish, Corsican, Creek, Crimean Tatar, Croatian, Czech, Danish, Dehu, Dutch, Eastern Arrernte, Eastern Oromo, Efik, English, Estonian, Faroese, Fijian, Filipino, Finnish, French, Friulian, Gagauz, Galician, Ganda, German, Gheg Albanian, Gilbertese, Gooniyandi, Guadeloupean Creole French, Guarani Mbyá, Guató, Gusii, Haitian, Hiligaynon, Hopi, Hungarian, Hän, Icelandic, Iloko, Inari Sami, Indonesian, Irish, Istro Romanian, Italian, Jamaican Creole English, Javanese, Jola-Fonyi, Kaapor, Kabuverdianu, Kaingang, Kala Lagaw Ya, Kalaallisut, Kalenjin, Kamba, Karajá, Karelian, Kashubian, Kekchí, Kenzi/Mattokki, Kikuyu, Kinyarwanda, Kongo, Korubo, Kölsch, Ladin, Latgalian, Latvian, Lithuanian, Lombard, Low German, Lower Sorbian, Luba-Lulua, Lule Sami, Luo, Luxembourgish, Makonde, Malagasy, Malay, Maltese, Mandinka, Mandjak, Mankanya, Manx, Maori, Mauritian Creole, Meriam Mir, Meru, Mirandese, Mohawk, Montenegrin, Moré-Kuyubim, Munsee, Murrinh-Patha, Mwani, Naga Pidgin, Neapolitan, Niuean, Nobiin, North Ndebele, Northern Kurdish, Northern Sami, Norwegian, Nyanja, Nyankole, Occitan, Orma, Pampanga, Papiamento, Pedi, Pemon, Piemontese, Polish, Portuguese, Potawatomi, Quechua, Romanian, Romansh, Rotokas, Rundi, Samoan, Sango, Sangu, Saramaccan, Sardinian, Scottish Gaelic, Sena, Serbian, Seri, Seselwa Creole French, Shanenawa, Shawnee, Shona, Sicilian, Silesian, Slovak, Slovenian, Soga, Somali, South Ndebele, Southern Aymara, Southern Sami, Southern Sotho, Spanish, Sranan Tongo, Sundanese, Swahili, Swedish, Swiss German, Tagalog, Tahitian, Tetun Dili, Tok Pisin, Tokelau, Tosk Albanian, Tumbuka, Turkish, Turkmen, Tuvalu, Tzotzil, Uab Meto, Ume Sami, Upper Sorbian, Uru-Eu-Wau-Wau, Venetian, Veps, Vietnamese, Võro, Walloon, Walser, Waray, Warekena, Warlpiri, Wayuu, Welsh, West Central Oromo, Western Abnaki, Western Frisian, Wolof, Xhosa, Yaroamë, Ye’Kwana, Zulu

</details>

A language is listed only if its whole alphabet is in the fonts. For Latin and Cyrillic, [`tools/languages.py`](tools/languages.py) checks this against the alphabets in the [Hyperglot](https://hyperglot.rosettatype.com) database. Greek, Arabic, Hebrew, Thai and emoji are not included. Other languages in Devanagari, such as Marathi and Nepali, are not listed because their special joined forms were not checked.

The three fonts differ only in how they look above 22 px:

| Above 22 px | Open Mincho Mono | Crisp | Pixel |
| --- | --- | --- | --- |
| Latin, Cyrillic and kana | Smooth | Hard-edged pixels | One-pixel strokes |
| Hindi, Chinese characters, Hangul and halfwidth katakana | Smooth | Smooth | One-pixel strokes |

## Bold and italic

All three fonts also come in three more styles. Install them next to the regular font, and apps will use them for bold and italic text. As with the regular fonts, install either the `.ttf` or the `.ttc` of a style, not both.

| Style | Open Mincho Mono | Open Mincho Mono Crisp | Open Mincho Mono Pixel |
|---|---|---|---|
| **Bold** | [.ttf](Open%20Mincho%20Mono%20Bold.ttf) or [.ttc](Open%20Mincho%20Mono%20Bold.ttc) | [.ttf](Open%20Mincho%20Mono%20Crisp%20Bold.ttf) or [.ttc](Open%20Mincho%20Mono%20Crisp%20Bold.ttc) | [.ttf](Open%20Mincho%20Mono%20Pixel%20Bold.ttf) or [.ttc](Open%20Mincho%20Mono%20Pixel%20Bold.ttc) |
| **Italic** | [.ttf](Open%20Mincho%20Mono%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Italic.ttc) | [.ttf](Open%20Mincho%20Mono%20Crisp%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Crisp%20Italic.ttc) | [.ttf](Open%20Mincho%20Mono%20Pixel%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Pixel%20Italic.ttc) |
| **Bold Italic** | [.ttf](Open%20Mincho%20Mono%20Bold%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Bold%20Italic.ttc) | [.ttf](Open%20Mincho%20Mono%20Crisp%20Bold%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Crisp%20Bold%20Italic.ttc) | [.ttf](Open%20Mincho%20Mono%20Pixel%20Bold%20Italic.ttf) or [.ttc](Open%20Mincho%20Mono%20Pixel%20Bold%20Italic.ttc) |

Every style has the same characters, cell width and line height as its regular font. Bold has thicker vertical strokes: two pixels wide in the pixel sizes. Above 22 px, all bold strokes of the Pixel font are two pixels wide, except in a few crowded letters at the smallest of those sizes. Italic is a slanted version of the regular letters, so it can reach slightly into the next cell, and some terminals may cut that off.

There are also comparisons of the styles [from 11 to 22 px](comparison-styles.png), and at large sizes for [Open Mincho Mono](comparison-smooth-styles.png), which is smooth, and for [Open Mincho Mono Crisp](comparison-large-pixels.png) and [Open Mincho Mono Pixel](comparison-one-pixel.png), which are not.

To rebuild everything, run [`tools/build_all.py`](tools/build_all.py). It runs the build steps in order, in a folder of its own. Open Mincho Mono files are about 36 MB, and Crisp files about 65 MB and Pixel files about 90 MB, because those store the letters of every size.

## Using it

- **Small sizes:** 11 to 22 px are pixel-sharp in all three fonts. The 10 px size is sans-serif.
- **Large sizes:** Open Mincho Mono is smooth from 23 px up. Open Mincho Mono Crisp has its own bitmaps for every size from 23 to 128 px, so one drawn pixel is always one screen pixel and edges are never smoothed. That is up to 96 pt at 100% display scaling. Open Mincho Mono Pixel covers the same sizes with strokes one pixel wide, so it looks lighter the larger it gets. Its dots are two pixels wide, or three in bold. Above 128 px, both use the smooth outlines, except that the Pixel font keeps the thin strokes of Chinese characters, Hangul, Hindi and halfwidth katakana.
- **Symbols:** arrows, mathematical signs, box drawing, blocks, common shapes and check marks, and currency signs are all one cell wide. Emoji are not included.
- **Smoothing:** some apps ignore the pixel sizes built into fonts. There, all three fonts look smooth at all sizes, unless smoothing is turned off in the app.

## Found a problem?

**If you notice any issues where Open Mincho doesn't properly adhere to your use-case inspired by the original Mincho font, please [open an issue](https://github.com/iairu/PatchedMincho/issues). This is an independent font, not affiliated with or endorsed by Microsoft. Please don't attach MS Mincho font files or characters copied from them.**

## What it is derived from

The unmodified source fonts are in [`derivedFrom`](derivedFrom).

**Latin letters**

| Size | Source | Licence | Obtained from |
|---|---|---|---|
| 11-14 px, and the smooth outlines above 22 px | [AR PL UMing](derivedFrom/uming) 0.2.20080216.2 | [Arphic Public License](derivedFrom/uming/license/english/ARPHICPL.TXT) | [Debian](https://deb.debian.org/debian/pool/main/f/fonts-arphic-uming/) |
| 15-16 px | [uni16m](derivedFrom/uni16m) 1.1 | [Unlicense](derivedFrom/uni16m/LICENSE), and [Sony's permission notice](derivedFrom/uni16m/LICENSE-Sony-8x16.txt) for its Latin letters | [bluebat/uni16m](https://github.com/bluebat/uni16m) |
| 17-18 px | [Ayu 18](derivedFrom/ayu) 1.7a | [Public domain](derivedFrom/ayu/README.txt) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-ayu/) |
| 19-22 px | [Kappa 20](derivedFrom/kappa20) 0.396, some symbols from [Ayu 20](derivedFrom/ayu) | [Public domain](derivedFrom/kappa20/README) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-kappa20/) |
| 10 px and some symbols | [misc-fixed](derivedFrom/misc-fixed) | [Public domain](derivedFrom/misc-fixed/COPYING) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-base/) |

**Other scripts**

| Characters | Source | Licence | Obtained from |
|---|---|---|---|
| Cyrillic | Up to 14 px [misc-fixed](derivedFrom/misc-fixed), 15 to 22 px drawn for this font, smooth outlines from [Hanazono Mincho](derivedFrom/hanazono) 20170904 | [Hanazono Font License](derivedFrom/hanazono/LICENSE.txt), which allows any use | [Debian](https://deb.debian.org/debian/pool/main/f/fonts-hanazono/) |
| Japanese kanji | Smooth outlines from Hanazono Mincho; [Shinonome](derivedFrom/shinonome) 0.9.11 for 11-17 px, Ayu 18 for 18-19 px, Kappa 20 for 20-22 px | Hanazono Font License; [public domain](derivedFrom/shinonome/LICENSE) | [Debian](https://deb.debian.org/debian/pool/main/x/xfonts-shinonome/) |
| Other Chinese characters, bopomofo, fullwidth forms | AR PL UMing. Its outlines were fitted to the pixels at 18-22 px. A few characters that it lacks come from Hanazono Mincho | Arphic Public License | as above |
| Hangul | [Baekmuk Batang](derivedFrom/baekmuk) 2.2 | [Permissive, notice required](BAEKMUK.txt) | [Debian](https://deb.debian.org/debian/pool/main/f/fonts-baekmuk/) |
| Halfwidth katakana | Hanazono Mincho, Shinonome, Ayu 18, Kappa 20 | as above | as above |
| Hindi (Devanagari) | Drawn for this font along the middle of the 24 px letters of [intlfonts](derivedFrom/intlfonts) 1.4.2 | Public domain, as marked in each file | [Debian](https://deb.debian.org/debian/pool/main/i/intlfonts/) |
| Symbols, box drawing | Drawn for this font ([`tools/symbols.py`](tools/symbols.py)) | Arphic Public License | |

Baekmuk Batang, Baekmuk Dotum, Baekmuk Gulim, and Baekmuk Headline are registered trademarks owned by Kim Jeong-Hwan.

**Kana:** the outlines and the 11-17 px sizes come from UMing, 18-19 px from Ayu 18, and 20-22 px from Kappa 20. At 10 px there are no kana bitmaps, so their outlines are used. Above 22 px, the Crisp font draws kana from the outlines, and the Pixel font thins them to one-pixel lines, as it does with all other scripts.

**Changes made on 2026-12-31:** the sources were combined into one monospaced pixel font, now called Open Mincho Mono Crisp. Accented letters, quotes, the euro sign, dashes, the ellipsis and the tilde were redrawn or repositioned. For Open Mincho Mono 2.000, UMing's Latin outlines were made 10% taller, moved to the baseline and given wider vertical strokes. Slashes, brackets, dashes, quotes and some other symbols were redrawn, thinned or repositioned. For versions 1.004 and 2.002, brackets, braces, guillemets and straight quotes were repositioned at some sizes, so that pairs line up. For version 1.005 of the Crisp font, the outlines were replaced by those of Open Mincho Mono, and the sizes from 23 to 128 px were drawn from them. For Open Mincho Mono Pixel 2.000, the sizes from 23 to 128 px were drawn anew with one-pixel strokes ([`tools/strokes.py`](tools/strokes.py)), and the rest was kept from the Crisp font. For version 3.000, the letters of more languages, the other scripts in the table above and symbols were added, and kana were thickened in the bold styles. In the Pixel font, the strokes of the added scripts were thinned to one pixel above 22 px ([`tools/skeletons.py`](tools/skeletons.py)). The same notices are inside the font files.

## Licence

All three fonts are under the [Arphic Public License](ARPHICPL.TXT). You may use, change and share it. If you share it, include `ARPHICPL.TXT` unaltered. If you change it, note in the font how and when, and keep it under the same licence.

The Latin letters at 15 and 16 px are based on a font that is Copyright 1989 by Sony Corp., so keep [Sony's permission notice](SONYPNTC.txt) with copies too. The Hangul is Copyright (c) 1986-2002 Kim Jeong-Hwan, so keep [its notice](BAEKMUK.txt) as well. The kanji and the smooth Cyrillic letters are from Hanazono Mincho, whose [licence](HANAZONO.txt) allows any use. [`LICENSE`](LICENSE) contains all four texts.

The fonts in `derivedFrom` keep their own licences, linked in the tables above.
