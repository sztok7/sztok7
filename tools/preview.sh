#!/usr/bin/env bash
# Render README.md through GitHub's own markdown renderer and screenshot it in light and dark.
# Output: .preview/light.png and .preview/dark.png
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/.preview"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
CSS="https://cdn.jsdelivr.net/npm/github-markdown-css@5/github-markdown"
mkdir -p "$OUT"

body="$(gh api markdown -f mode=gfm -f text="$(cat "$ROOT/README.md")")"

page() { # $1 = light|dark, $2 = page background
  cat > "$OUT/$1.html" <<EOF
<!DOCTYPE html>
<html><head><meta charset="utf-8">
<base href="file://$ROOT/">
<link rel="stylesheet" href="$CSS-$1.css">
<style>body{background:$2;margin:0}.markdown-body{box-sizing:border-box;max-width:830px;margin:0 auto;padding:24px}</style>
</head><body><article class="markdown-body">
$body
</article></body></html>
EOF
}

page light "#ffffff"
page dark "#0d1117"

"$CHROME" --headless=new --disable-gpu --hide-scrollbars --window-size=1100,1300 \
  --blink-settings=preferredColorScheme=1 \
  --screenshot="$OUT/light.png" "file://$OUT/light.html" 2>/dev/null
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --window-size=1100,1300 \
  --force-dark-mode --blink-settings=preferredColorScheme=0 \
  --screenshot="$OUT/dark.png" "file://$OUT/dark.html" 2>/dev/null

echo "$OUT/light.png"
echo "$OUT/dark.png"
