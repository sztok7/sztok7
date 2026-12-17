"""Render the pull-request header and the split diff as one SVG."""
from html import escape

from gen.theme import THEMES
from gen.worddiff import diff_words

WIDTH = 780  # GitHub's profile README column; at or below it the image shows 1:1
MID = WIDTH // 2
FONT = 12
CHAR_W = 7.23  # monospace advance at 12px; every code <text> is pinned to it with textLength
ROW_H = 20
GUTTER = 36  # line-number column
SIGN_DX = 6  # "-"/"+" sign, from the end of the gutter
TEXT_DX = 18  # line text, from the end of the gutter
WRAP = int((MID - GUTTER - TEXT_DX - 2) // CHAR_W)

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
UI = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"

PR_ICON = (
    "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Z"
    "m5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5"
    "a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354Z"
    "M3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Z"
    "m8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z"
)


def _num(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _rect(x, y, w, h, fill, cls=None, rx=0) -> str:
    c = f' class="{cls}"' if cls else ""
    r = f' rx="{rx}"' if rx else ""
    return f'<rect{c} x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}"{r} fill="{fill}"/>'


def mono_text(x, y, s, fill, cls="code", size=FONT, weight=None) -> str:
    """Monospace text pinned to CHAR_W per character, so offsets line up in any monospace font."""
    if not s:
        return ""
    w = f' font-weight="{weight}"' if weight else ""
    length = len(s) * CHAR_W * size / FONT
    return (
        f'<text class="{cls}" x="{_num(x)}" y="{_num(y)}" font-family="{MONO}" font-size="{size}"{w} '
        f'fill="{fill}" xml:space="preserve" textLength="{_num(length)}" lengthAdjust="spacingAndGlyphs">'
        f"{escape(s, quote=True)}</text>"
    )


def ui_text(x, y, s, fill, size=14, weight=None, em=0.55) -> str:
    """Proportional text, pinned to an estimated width so whatever sits after it doesn't collide."""
    w = f' font-weight="{weight}"' if weight else ""
    length = len(s) * size * em
    return (
        f'<text x="{_num(x)}" y="{_num(y)}" font-family="{UI}" font-size="{size}"{w} fill="{fill}" '
        f'xml:space="preserve" textLength="{_num(length)}" lengthAdjust="spacingAndGlyphs">'
        f"{escape(s, quote=True)}</text>"
    ), length


def _greedy(s: str, width: int) -> list[tuple[int, int]]:
    rows, start = [], 0
    while len(s) - start > width:
        cut = s.rfind(" ", start, start + width + 1)
        if cut <= start:
            rows.append((start, start + width))
            start += width
        else:
            rows.append((start, cut))
            start = cut + 1
    rows.append((start, len(s)))
    return rows


def wrap(s: str, width: int = WRAP) -> list[tuple[int, int]]:
    """Split s into rows of at most `width` chars, breaking at spaces; returns (start, end) offsets.

    Rows are balanced: the narrowest width that still needs the same number of rows is used,
    so a wrapped line never leaves a lone word on its last row.
    """
    rows = _greedy(s, width)
    if len(rows) == 1:
        return rows
    if len(rows) == 2:
        # Prefer breaking right after a comma, closest to the middle, when both halves fit.
        cuts = [i for i in range(1, len(s)) if s[i] == " " and s[i - 1] == ","
                and i <= width and len(s) - i - 1 <= width]
        if cuts:
            cut = min(cuts, key=lambda i: abs(i - len(s) / 2))
            return [(0, cut), (cut + 1, len(s))]
    for w in range(-(-len(s) // len(rows)), width + 1):
        balanced = _greedy(s, w)
        if len(balanced) == len(rows):
            return balanced
    return rows


def _half(x0, y, n, rows_total, text, segs, side, t) -> list[str]:
    line_bg, num_bg, word_bg, sign = (
        (t["del_line"], t["del_num"], t["del_word"], "-") if side == "del"
        else (t["add_line"], t["add_num"], t["add_word"], "+")
    )
    h = rows_total * ROW_H
    out = [
        _rect(x0, y, GUTTER, h, num_bg, cls=f"{side}-num"),
        _rect(x0 + GUTTER, y, MID - GUTTER, h, line_bg, cls=f"{side}-line"),
    ]
    num = str(n)
    out.append(mono_text(x0 + GUTTER - 8 - len(num) * CHAR_W, y + 14, num, t["fg"], cls="num"))
    out.append(mono_text(x0 + GUTTER + SIGN_DX, y + 14, sign, t["fg"], cls="sign"))
    flags = [c for seg, changed in segs for c in [changed] * len(seg)]
    tx = x0 + GUTTER + TEXT_DX
    texts = []
    for r, (a, b) in enumerate(wrap(text)):
        ry = y + r * ROW_H
        k = a
        while k < b:
            if flags[k]:
                e = k
                while e < b and flags[e]:
                    e += 1
                out.append(_rect(tx + (k - a) * CHAR_W, ry + 1, (e - k) * CHAR_W, ROW_H - 2, word_bg, rx=2))
                k = e
            else:
                k += 1
        texts.append(mono_text(tx, ry + 14, text[a:b], t["fg"]))
    return out + texts


def render_pr_svg(pr: dict, theme: str) -> str:
    t = THEMES[theme]
    lines = pr["lines"]
    n = len(lines)
    parts: list[str] = []

    # Title and "Open" pill.
    parts.append(
        f'<text x="0" y="34" font-family="{UI}" font-size="26" fill="{t["fg"]}">{escape(pr["title"])}'
        f'<tspan fill="{t["muted"]}"> #{pr["number"]}</tspan></text>'
    )
    parts.append(_rect(0, 52, 80, 30, t["green_btn"], rx=15))
    parts.append(f'<path transform="translate(12 59)" fill="#ffffff" d="{PR_ICON}"/>')
    parts.append(ui_text(33, 72, "Open", "#ffffff", size=14, weight="600", em=0.6)[0])
    x = 92
    for piece, kind in ((pr["author"], "author"), (" wants to merge into ", "muted"), (pr["base"], "chip"),
                        (" from ", "muted"), (pr["head"], "chip")):
        if kind == "chip":
            w = len(piece) * CHAR_W + 12
            parts.append(_rect(x, 56, w, 22, t["branch_bg"], rx=6))
            parts.append(mono_text(x + 6, 71, piece, t["link"], cls="chip"))
            x += w
        else:
            svg, w = ui_text(x, 72, piece, t["fg"] if kind == "author" else t["muted"],
                             weight="600" if kind == "author" else None, em=0.6 if kind == "author" else 0.5)
            parts.append(svg)
            x += w

    # File box: header bar, hunk row, split rows.
    top = 100
    head_h = 36
    body: list[str] = [_rect(0, top, WIDTH, head_h, t["header_bg"])]
    bx = 12
    body.append(mono_text(bx, top + 23, "▾", t["muted"], cls="caret"))
    bx += 2 * CHAR_W
    body.append(mono_text(bx, top + 23, pr["file"], t["fg"], cls="file"))
    bx += (len(pr["file"]) + 1) * CHAR_W
    body.append(mono_text(bx, top + 23, f"+{n}", t["add_text"], cls="stat"))
    bx += (len(str(n)) + 2) * CHAR_W
    body.append(mono_text(bx, top + 23, f"−{n}", t["del_text"], cls="stat"))
    bx += (len(str(n)) + 2) * CHAR_W
    for i, colour in enumerate([t["add_text"]] * 2 + [t["del_text"]] * 2 + [t["border"]]):
        body.append(_rect(bx + i * 10, top + 14, 8, 8, colour, rx=1))
    body.append(f'<line x1="0" y1="{top + head_h}" x2="{WIDTH}" y2="{top + head_h}" stroke="{t["border"]}"/>')

    y = top + head_h + 1
    body.append(_rect(0, y, WIDTH, ROW_H, t["hunk_bg"]))
    body.append(mono_text(GUTTER + 8, y + 14, f"@@ -1,{n} +1,{n} @@ {pr['hunk']}", t["muted"], cls="hunk"))
    y += ROW_H

    rows_top = y
    for i, line in enumerate(lines, start=1):
        old_segs, new_segs = diff_words(line["old"], line["new"])
        rows = max(len(wrap(line["old"])), len(wrap(line["new"])))
        body.append(f'<g class="row" rows="{rows}">')
        body += _half(0, y, i, rows, line["old"], old_segs, "del", t)
        body += _half(MID, y, i, rows, line["new"], new_segs, "add", t)
        body.append("</g>")
        y += rows * ROW_H

    body.append(f'<line x1="{MID}" y1="{rows_top}" x2="{MID}" y2="{y}" stroke="{t["border"]}"/>')
    box_h = y - top
    height = y + 2
    clip = f'<clipPath id="box"><rect x="0.5" y="{top + 0.5}" width="{WIDTH - 1}" height="{box_h - 1}" rx="6"/></clipPath>'
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img">',
        f"<title>{escape(pr['title'])}: {escape(pr['hunk'])}</title>",
        _rect(0, 0, WIDTH, height, t["bg"]),
        f"<defs>{clip}</defs>",
        *parts,
        '<g clip-path="url(#box)">',
        *body,
        "</g>",
        f'<rect x="0.5" y="{top + 0.5}" width="{WIDTH - 1}" height="{box_h - 1}" rx="6" fill="none" stroke="{t["border"]}"/>',
        "</svg>",
    ]
    return "\n".join(out) + "\n"
