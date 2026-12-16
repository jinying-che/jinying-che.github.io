#!/usr/bin/env bash
# Render a house-style diagram directory: diagram.py -> diagram.svg -> diagram.png
#
#   scripts/diagram/render.sh diagrams/<key>/<name>            # generate, check, render
#   scripts/diagram/render.sh diagrams/<key>/<name> --publish  # ...and copy to static/images/<key>_<name>.png
#
# Needs rsvg-convert and the "Noto Sans SC" font (see the svg-diagram skill, Setup).
set -euo pipefail

usage() { echo "usage: $0 diagrams/<key>/<name> [--publish]" >&2; exit 2; }
[ $# -ge 1 ] || usage
dir=${1%/}
publish=${2:-}
[ -z "$publish" ] || [ "$publish" = "--publish" ] || usage

root=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
cd "$root"
[ -d "$dir" ] || { echo "no such directory: $dir" >&2; exit 2; }

# 1. generate + layout-check (generators exit non-zero on layout errors)
if [ -f "$dir/diagram.py" ]; then
  python3 "$dir/diagram.py"
fi
svg=$dir/diagram.svg
png=$dir/diagram.png
[ -f "$svg" ] || { echo "missing $svg" >&2; exit 1; }

# 2. toolchain
if ! command -v rsvg-convert >/dev/null; then
  echo "rsvg-convert not found. macOS: brew install librsvg   Debian: sudo apt install librsvg2-bin" >&2
  exit 1
fi
font=$(fc-match -f '%{family}' 'Noto Sans SC' 2>/dev/null || true)
case "$font" in
  *"Noto Sans"*) ;;
  *)
    echo "font 'Noto Sans SC' not available (fontconfig picked: ${font:-nothing})." >&2
    echo "Rendering now would silently fall back to another font and break the layout." >&2
    echo "Install it, see the svg-diagram skill, section Setup." >&2
    exit 1 ;;
esac

# 3. render at 2x with a 24px white margin (matches existing diagrams)
read -r w h < <(sed -nE '1,3s/.*<svg[^>]* width="([0-9]+)" height="([0-9]+)".*/\1 \2/p' "$svg" | head -1)
[ -n "${w:-}" ] && [ -n "${h:-}" ] || { echo "cannot read width/height from $svg" >&2; exit 1; }
rsvg-convert --zoom=2 --left=48 --top=48 \
  --page-width=$(( (w + 48) * 2 )) --page-height=$(( (h + 48) * 2 )) \
  --background-color=white "$svg" -o "$png"
echo "rendered $png ($(( (w + 48) * 2 ))x$(( (h + 48) * 2 )))"

# 4. publish the copy Hugo serves
if [ "$publish" = "--publish" ]; then
  key=$(basename "$(dirname "$dir")")
  name=$(basename "$dir")
  dest=static/images/${key}_${name}.png
  cp "$png" "$dest"
  echo "published $dest  ->  embed with: ![<alt text>](/images/${key}_${name}.png)"
fi
