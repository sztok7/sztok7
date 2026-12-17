"""Render the merge box (status row + "Merge pull request" button) as an SVG."""
from html import escape

from gen.pr_svg import UI, WIDTH, _rect, ui_text
from gen.theme import THEMES

MERGE_ICON = (
    "M5.45 5.154A4.25 4.25 0 0 0 9.25 7.5h1.378a2.251 2.251 0 1 1 0 1.5H9.25A5.734 5.734 0 0 1 5 7.123v3.505"
    "a2.25 2.25 0 1 1-1.5 0V5.372a2.25 2.25 0 1 1 1.95-.218ZM4.25 13.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Z"
    "m8.5-4.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5ZM5 3.25a.75.75 0 1 0 0 .001Z"
)
CHECK_ICON = (
    "M13.78 4.22a.75.75 0 0 1 0 1.06l-7.25 7.25a.75.75 0 0 1-1.06 0L2.22 9.28a.751.751 0 0 1 .018-1.042"
    ".751.751 0 0 1 1.042-.018L6 10.94l6.72-6.72a.75.75 0 0 1 1.06 0Z"
)

ICON_W = 40
GAP = 16
ROW1_H = 72
ROW2_H = 60


def render_merge_svg(merge: dict, theme: str) -> str:
    t = THEMES[theme]
    box_x = ICON_W + GAP
    box_w = WIDTH - box_x
    height = ROW1_H + ROW2_H + 2
    parts = [
        _rect(0, 0, WIDTH, height, t["bg"]),
        # Merge icon tile.
        _rect(0, 1, ICON_W, ICON_W, t["green_btn"], rx=6),
        f'<path transform="translate(12 13)" fill="#ffffff" d="{MERGE_ICON}"/>',
        # Second row background (drawn first, under the border).
        f'<clipPath id="mbox"><rect x="{box_x + 0.5}" y="0.5" width="{box_w - 1}" height="{height - 1}" rx="6"/></clipPath>',
        f'<g clip-path="url(#mbox)">',
        _rect(box_x, ROW1_H, box_w, ROW2_H + 2, t["header_bg"]),
        f'<line x1="{box_x}" y1="{ROW1_H}" x2="{WIDTH}" y2="{ROW1_H}" stroke="{t["border"]}"/>',
        "</g>",
        f'<rect x="{box_x + 0.5}" y="0.5" width="{box_w - 1}" height="{height - 1}" rx="6" fill="none" stroke="{t["green_btn"]}"/>',
        # Status row: green check circle + two lines.
        f'<circle cx="{box_x + 32}" cy="{ROW1_H / 2}" r="16" fill="{t["green_btn"]}"/>',
        f'<path transform="translate({box_x + 24} {ROW1_H / 2 - 8})" fill="#ffffff" d="{CHECK_ICON}"/>',
        f'<text x="{box_x + 60}" y="31" font-family="{UI}" font-size="14" font-weight="600" fill="{t["fg"]}">'
        f'{escape(merge["status_title"])}</text>',
        f'<text x="{box_x + 60}" y="51" font-family="{UI}" font-size="13" fill="{t["muted"]}">'
        f'{escape(merge["status_sub"])}</text>',
    ]
    # Button.
    _, label_w = ui_text(0, 0, merge["button"], "#ffffff", size=14, weight="600", em=0.58)
    btn_w = label_w + 32
    btn_y = ROW1_H + (ROW2_H - 32) / 2
    parts.append(_rect(box_x + 16, btn_y, btn_w, 32, t["green_btn"], rx=6))
    parts.append(ui_text(box_x + 32, btn_y + 21, merge["button"], "#ffffff", size=14, weight="600", em=0.58)[0])

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img">',
        f"<title>{escape(merge['button'])}</title>",
        *parts,
        "</svg>",
    ]
    return "\n".join(out) + "\n"
