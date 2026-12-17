"""README.md: the page as a grid of linked image tiles.

Tiles sit inline with align="top" (vertical-align: top), rows are split by <br>, and nothing else
is in the paragraph, so tiles touch with no gaps. Each row's widths add up to at most 100%.
"""
import math
from html import escape

from gen.page import WIDTH, render_page


# Below 1012px GitHub's README column is too narrow for tile rows to stay above the text line
# height, so phones get the whole page as one image in the first tile and a blank everywhere else.
PHONE = "max-width: 1011px"
FULL = "assets/tiles/full"
BLANK = "assets/tiles/blank.svg"


def tile_name(row: int, col: int) -> str:
    return f"assets/tiles/r{row:02d}c{col}"


def _pct(w: int) -> str:
    """w as a % of WIDTH, rounded UP at 6 decimals.

    Browsers floor % widths to sub-pixel units; rounding down would make the image 1/64px narrow,
    get it resampled and show the seam. Rounding up lands exactly on w (a row overshoots by
    microns, which the same flooring removes).
    """
    if w == WIDTH:
        return "100"
    return f"{math.ceil(w / WIDTH * 100 * 1_000_000) / 1_000_000:.6f}".rstrip("0").rstrip(".")


def render_readme(content: dict) -> str:
    _, _, rows = render_page(content, "light")
    out = []
    for r, row in enumerate(rows):
        cells = []
        for c, tile in enumerate(row):
            name = tile_name(r, c)
            phone_dark, phone_light = (
                (f"{FULL}-dark.svg", f"{FULL}-light.svg") if (r, c) == (0, 0) else (BLANK, BLANK))
            cells.append(
                f'<a href="{escape(tile.href, quote=True)}"><picture>'
                f'<source media="({PHONE}) and (prefers-color-scheme: dark)" srcset="{phone_dark}">'
                f'<source media="({PHONE})" srcset="{phone_light}">'
                f'<source media="(prefers-color-scheme: dark)" srcset="{name}-dark.svg">'
                f'<img src="{name}-light.svg" align="top" width="{_pct(tile.w)}%" alt="{escape(tile.alt, quote=True)}">'
                "</picture></a>"
            )
        out.append("".join(cells))
    return "<p>" + "<br>".join(out) + "</p>\n"
