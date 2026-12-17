"""Cut the page into tile rows so each link gets a tile that hugs its text.

Rules (GitHub lays tiles out inline, one paragraph line per row):
- every row is at least STRUT px tall, or the 24px line box leaves a gap under it;
- a link's tile is its text box plus PAD_X on each side, and as tall as its row;
- everything that isn't a link is DEAD space, linked to the profile (an unlinked image would
  open the raw image file instead).
"""
from dataclasses import dataclass, replace

from gen.tile import Tile

STRUT = 24
PAD_X = 2
DEAD = "https://github.com/sztok7"


@dataclass(frozen=True)
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float
    href: str
    alt: str


@dataclass
class _Seg:
    top: int
    bot: int
    rects: list  # links in this row; empty = dead

    @property
    def h(self) -> int:
        return self.bot - self.top


def _x_overlap(a0, a1, b0, b1) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def _text_overlap(top: int, bot: int, lines: list[Rect], seg: _Seg) -> float:
    total = 0.0
    for line in lines:
        if line.y1 <= top or line.y0 >= bot:
            continue
        for r in seg.rects:
            total += _x_overlap(line.x0, line.x1, r.x0 - PAD_X, r.x1 + PAD_X)
    return total


def _segments(height: int, links: list[Rect]) -> list[_Seg]:
    groups: list[_Seg] = []
    for r in sorted(links, key=lambda r: r.y0):
        top, bot = int(r.y0), -(-int(r.y1 * 1000) // 1000)
        if groups and top < groups[-1].bot:
            groups[-1].bot = max(groups[-1].bot, bot)
            groups[-1].rects.append(r)
        else:
            groups.append(_Seg(top, bot, [r]))
    segs, y = [], 0
    for g in groups:
        if g.top > y:
            segs.append(_Seg(y, g.top, []))
        segs.append(g)
        y = g.bot
    if y < height:
        segs.append(_Seg(y, height, []))
    return segs


def _absorb_short_dead(segs: list[_Seg], lines: list[Rect]) -> list[_Seg]:
    out: list[_Seg] = []
    i = 0
    while i < len(segs):
        s = segs[i]
        if s.rects or s.h >= STRUT:
            out.append(s)
            i += 1
            continue
        prev = out[-1] if out and out[-1].rects else None
        nxt = segs[i + 1] if i + 1 < len(segs) and segs[i + 1].rects else None
        if prev is None and nxt is None:
            out.append(s)  # nothing to merge into; _grow_short handles it
        elif nxt is None:
            prev.bot = s.bot
        elif prev is None:
            nxt.top = s.top
        else:
            up = _text_overlap(s.top, s.bot, lines, prev)
            down = _text_overlap(s.top, s.bot, lines, nxt)
            if up < down:
                prev.bot = s.bot
            elif down < up:
                nxt.top = s.top
            else:
                mid = (s.top + s.bot) // 2
                prev.bot, nxt.top = mid, mid
        i += 1
    return out


def _grow_short(segs: list[_Seg], lines: list[Rect]) -> list[_Seg]:
    i = 0
    while i < len(segs):
        s = segs[i]
        need = STRUT - s.h
        if need <= 0:
            i += 1
            continue
        # Borrow from a neighbour that stays at least STRUT tall, preferring dead space.
        options = [j for j in (i - 1, i + 1) if 0 <= j < len(segs)]
        options.sort(key=lambda j: (bool(segs[j].rects), -segs[j].h))
        for j in options:
            n = segs[j]
            if n.h - need >= STRUT:
                if j < i:
                    n.bot -= need
                    s.top -= need
                else:
                    n.top += need
                    s.bot += need
                break
        else:
            # No neighbour can lend without dropping under STRUT: take a whole dead neighbour,
            # the one whose text this row's links don't sit over.
            dead = [j for j in (i - 1, i + 1) if 0 <= j < len(segs) and not segs[j].rects]
            if not dead:
                raise ValueError(f"row {s.top}-{s.bot} is {s.h}px and no neighbour can spare {need}px")
            j = min(dead, key=lambda j: (_text_overlap(segs[j].top, segs[j].bot, lines, s), segs[j].h))
            s.top, s.bot = min(s.top, segs[j].top), max(s.bot, segs[j].bot)
            del segs[j]
            i = 0  # re-check from the top: neighbours changed
            continue
        i += 1
    return [s for s in segs if s.h > 0]


def _row_tiles(width: int, seg: _Seg) -> list[Tile]:
    if not seg.rects:
        return [Tile(0, seg.top, width, seg.h, DEAD, "")]
    rects = sorted(seg.rects, key=lambda r: r.x0)
    for a, b in zip(rects, rects[1:]):
        if a.x1 > b.x0:
            raise ValueError(f"links {a.alt!r} and {b.alt!r} overlap on one row")
    spans = []
    for k, r in enumerate(rects):
        x0 = max(0, int(r.x0) - PAD_X)
        x1 = min(width, -(-int(r.x1 * 1000) // 1000) + PAD_X)
        if spans and x0 < spans[-1][1]:  # padding collided: meet in the middle
            mid = (spans[-1][1] + x0) // 2
            spans[-1][1], x0 = mid, mid
        spans.append([x0, x1, r])
    tiles, x = [], 0
    for x0, x1, r in spans:
        if x0 > x:
            tiles.append(Tile(x, seg.top, x0 - x, seg.h, DEAD, ""))
        tiles.append(Tile(x0, seg.top, x1 - x0, seg.h, r.href, r.alt))
        x = x1
    if x < width:
        tiles.append(Tile(x, seg.top, width - x, seg.h, DEAD, ""))
    return tiles


def layout_tiles(width: int, height: int, links: list[Rect], lines: list[Rect]) -> list[list[Tile]]:
    """Tile rows covering width x height. `lines` are non-link text boxes, used to decide which
    row a short strip of text joins (the one whose links don't sit over that text)."""
    segs = _grow_short(_absorb_short_dead(_segments(height, links), lines), lines)
    return [_row_tiles(width, s) for s in segs]


__all__ = ["DEAD", "PAD_X", "STRUT", "Rect", "Tile", "layout_tiles", "replace"]
