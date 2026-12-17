"""Render the merge box as two images that sit side by side in the README.

GitHub lets each README image link to one place only, so the box is cut at SPLIT:
the left image (status + "Merge pull request") links to email, the right image
("You can also review this on LinkedIn.") links to LinkedIn. Each half draws its own
part of the border and backgrounds, so the seam is invisible when they touch.
"""
from html import escape

from gen.pr_svg import UI, WIDTH, _num, _rect, ui_text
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
BOX_X = ICON_W + GAP
ROW1_H = 72
ROW2_H = 60
HEIGHT = ROW1_H + ROW2_H + 2
SPLIT = 520  # x where the left (email) image ends and the right (LinkedIn) image starts


def _svg(width: int, title: str, parts: list[str]) -> str:
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{HEIGHT}" '
        f'viewBox="0 0 {width} {HEIGHT}" role="img">',
        f"<title>{escape(title)}</title>",
        *parts,
        "</svg>",
    ]) + "\n"


def _box(x: float, w: float, t: dict, clip_id: str) -> list[str]:
    """Box background, row divider and border between x and x+w (may extend past the canvas)."""
    return [
        f'<clipPath id="{clip_id}"><rect x="{_num(x + 0.5)}" y="0.5" width="{_num(w - 1)}" '
        f'height="{HEIGHT - 1}" rx="6"/></clipPath>',
        f'<g clip-path="url(#{clip_id})">',
        _rect(x, ROW1_H, w, ROW2_H + 2, t["header_bg"]),
        f'<line x1="{_num(x)}" y1="{ROW1_H}" x2="{_num(x + w)}" y2="{ROW1_H}" stroke="{t["border"]}"/>',
        "</g>",
        f'<rect x="{_num(x + 0.5)}" y="0.5" width="{_num(w - 1)}" height="{HEIGHT - 1}" rx="6" '
        f'fill="none" stroke="{t["green_btn"]}"/>',
    ]


def render_merge_svgs(merge: dict, theme: str) -> tuple[str, str]:
    """Return (left_svg, right_svg); their widths add up to WIDTH and their heights match."""
    t = THEMES[theme]
    overhang = 20  # box edges pushed past the seam so neither half draws a border there

    left = [
        _rect(0, 0, SPLIT, HEIGHT, t["bg"]),
        _rect(0, 1, ICON_W, ICON_W, t["green_btn"], rx=6),
        f'<path transform="translate(12 13)" fill="#ffffff" d="{MERGE_ICON}"/>',
        *_box(BOX_X, SPLIT - BOX_X + overhang, t, "mleft"),
        f'<circle cx="{BOX_X + 32}" cy="{ROW1_H / 2}" r="16" fill="{t["green_btn"]}"/>',
        f'<path transform="translate({BOX_X + 24} {ROW1_H / 2 - 8})" fill="#ffffff" d="{CHECK_ICON}"/>',
        ui_text(BOX_X + 60, 31, merge["status_title"], t["fg"], size=14, weight="600", em=0.55)[0],
        ui_text(BOX_X + 60, 51, merge["status_sub"], t["muted"], size=13, em=0.5)[0],
    ]
    _, label_w = ui_text(0, 0, merge["button"], "#ffffff", size=14, weight="600", em=0.58)
    btn_y = ROW1_H + (ROW2_H - 32) / 2
    left.append(_rect(BOX_X + 16, btn_y, label_w + 32, 32, t["green_btn"], rx=6))
    left.append(ui_text(BOX_X + 32, btn_y + 21, merge["button"], "#ffffff", size=14, weight="600", em=0.58)[0])

    right_w = WIDTH - SPLIT
    line = merge["linkedin_before"] + merge["linkedin_text"] + merge["linkedin_after"]
    size, em = 13, 0.5
    right = [
        _rect(0, 0, right_w, HEIGHT, t["bg"]),
        *_box(-overhang, right_w + overhang, t, "mright"),
        f'<text x="8" y="{_num(btn_y + 21)}" font-family="{UI}" font-size="{size}" fill="{t["muted"]}" '
        f'xml:space="preserve" textLength="{_num(len(line) * size * em)}" lengthAdjust="spacingAndGlyphs">'
        f'{escape(merge["linkedin_before"])}<tspan fill="{t["link"]}">{escape(merge["linkedin_text"])}</tspan>'
        f'{escape(merge["linkedin_after"])}</text>',
    ]
    return (
        _svg(SPLIT, merge["button"], left),
        _svg(right_w, merge["linkedin_text"], right),
    )
