"""A tile: a window (x, y, w, h) onto the page that links to href."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Tile:
    x: int
    y: int
    w: int
    h: int
    href: str
    alt: str
