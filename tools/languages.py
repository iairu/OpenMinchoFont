#!/usr/bin/env python3
"""List the languages in Latin and Cyrillic script whose whole alphabet is in a font.

The alphabets come from the Hyperglot database (pip install hyperglot). Every letter must be
in the font as one character; living languages with a checked alphabet only.
Usage: languages.py FONT.ttf
"""
import sys
import unicodedata

from fontTools.ttLib import TTFont
from hyperglot.languages import Languages


def main():
    has = set(TTFont(sys.argv[1]).getBestCmap())
    for script in ("Latin", "Cyrillic"):
        names = []
        for language in Languages().values():
            if language.get("status", "living") != "living" or language.get("validity") not in ("preliminary", "verified"):
                continue
            for o in language.get("orthographies", []):
                letters = unicodedata.normalize("NFC", o.get("base") or "").replace(" ", "")
                if o.get("script") == script and o.get("status", "primary") == "primary" and letters and all(
                        ord(c) in has for c in letters + letters.upper().replace("SS", "ß")):
                    names.append(language.get("preferred_name") or language["name"])
                    break
        print(f"{script} ({len(names)}): {', '.join(sorted(set(names)))}\n")


if __name__ == "__main__":
    main()
