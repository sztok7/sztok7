"""One tile = the full page in a <foreignObject>, shifted by (-x, -y) so the tile shows its window.

The offset is on the foreignObject, not the viewBox: WebKit ignores viewBox offsets for
foreignObject content that creates its own layers.
"""
from html import escape

from gen.page import Tile


def tile_svg(page_html: str, width: int, height: int, tile: Tile) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{tile.w}" height="{tile.h}" '
        f'viewBox="0 0 {tile.w} {tile.h}" preserveAspectRatio="none" role="img">'
        f"<title>{escape(tile.alt)}</title>"
        f'<foreignObject x="{-tile.x}" y="{-tile.y}" width="{width}" height="{height}">{page_html}</foreignObject>'
        "</svg>\n"
    )
