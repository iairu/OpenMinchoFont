#!/bin/bash
# Put the release files in a folder: one zip per font type, every font as a
# file of its own, and the licence files.
# Usage: tools/package_release.sh VERSION FOLDER
set -euo pipefail
version=$1
mkdir -p "$2"
out=$(cd "$2" && pwd)
cd "$(dirname "$0")/.."

pids=()
for type in "" " Crisp" " Pixel"; do
  files=()
  for style in "" " Bold" " Italic" " Bold Italic"; do
    font="Open Mincho Mono$type$style.ttf"
    # The version in the font's head table must be the one being released.
    python3 - "$font" "$version" <<'PY'
import struct, sys
data = open(sys.argv[1], "rb").read()
for i in range(struct.unpack(">H", data[4:6])[0]):
    tag, _, offset, _ = struct.unpack(">4sLLL", data[12 + 16 * i:28 + 16 * i])
    if tag == b"head":
        found = "%.3f" % (struct.unpack(">L", data[offset + 4:offset + 8])[0] / 65536)
        if found != sys.argv[2]:
            sys.exit(f"{sys.argv[1]} is version {found}, not {sys.argv[2]}")
        break
else:
    sys.exit(f"{sys.argv[1]} has no head table")
PY
    short=${style// /}
    cp "$font" "$out/OpenMinchoMono${type# }-${short:-Regular}.ttf"
    files+=("$font")
  done
  zip -qj "$out/OpenMinchoMono${type# }-$version.zip" "${files[@]}" \
    LICENSE ARPHICPL.TXT SONYPNTC.txt BAEKMUK.txt HANAZONO.txt README.md &
  pids+=($!)
done
for pid in "${pids[@]}"; do wait "$pid"; done
cp LICENSE ARPHICPL.TXT "$out/"
