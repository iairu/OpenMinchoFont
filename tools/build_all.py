#!/usr/bin/env python3
"""Build all twelve fonts from the sources in derivedFrom and tools/base.

Works in a folder of its own and copies the finished .ttf and .ttc files to the
repository root. Takes about seven minutes on four cores.

Needs: fonttools skia-pathops ttfautohint-py freetype-py numpy pillow
Usage: python3 tools/build_all.py [build folder]
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEPS = ["build_letters", "build_styles", "build_smooth", "build_smooth_styles", "build_large_pixels",
         "build_one_pixel", "build_world"]


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="open-mincho-")
    os.makedirs(folder, exist_ok=True)
    for name in ("tools", "derivedFrom"):
        if not os.path.exists(os.path.join(folder, name)):
            os.symlink(os.path.join(ROOT, name), os.path.join(folder, name))
    for step in STEPS:
        print("==", step, flush=True)
        subprocess.run([sys.executable, os.path.join("tools", step + ".py")], cwd=folder, check=True)
    for name in sorted(os.listdir(folder)):
        if name.endswith((".ttf", ".ttc")):
            shutil.copy(os.path.join(folder, name), os.path.join(ROOT, name))


if __name__ == "__main__":
    main()
