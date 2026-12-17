#!/usr/bin/env bash
# Measure per-character advance widths of the UI font stack with headless Chrome and
# write gen/metrics.json. The build uses it to wrap comment text and to place link-tile
# boundaries. Re-run only if the font stack or sizes in gen/page.py change.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cat > "$TMP/m.html" <<'EOF'
<!DOCTYPE html><html><body><script>
const UI = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif";
const chars = [];
for (let c = 32; c < 127; c++) chars.push(String.fromCharCode(c));
for (const c of "·—–’“”…🏆🥈") chars.push(c);
const ctx = document.createElement("canvas").getContext("2d");
const out = {};
for (const [key, font] of [["14", `14px ${UI}`], ["14b", `600 14px ${UI}`], ["12", `12px ${UI}`]]) {
  ctx.font = font;
  out[key] = {};
  for (const ch of chars) out[key][ch] = Math.round(ctx.measureText(ch).width * 1000) / 1000;
}
document.body.textContent = JSON.stringify(out);
</script></body></html>
EOF

"$CHROME" --headless=new --disable-gpu --dump-dom "file://$TMP/m.html" 2>/dev/null \
  | python3 -c '
import html, json, re, sys
dom = sys.stdin.read()
text = html.unescape(re.search(r"<body>(.*)</body>", dom, re.S).group(1)).strip()
json.dump(json.loads(text), open(sys.argv[1], "w"), ensure_ascii=False, sort_keys=True, indent=0)
' "$ROOT/gen/metrics.json"
echo "$ROOT/gen/metrics.json"
