"""The whole profile page as one fixed-size XHTML block, plus the tile grid that cuts it into links.

The page is the approved mockup's HTML/CSS, laid out with explicit pixel heights so its size is
known without a browser. gen/tiles.py wraps it in SVG <foreignObject>; each tile shows a window
of the same page and links to one URL.
"""
import base64
import json
from dataclasses import dataclass
from html import escape
from pathlib import Path

from gen.worddiff import diff_words

HERE = Path(__file__).resolve().parent
METRICS = json.loads((HERE / "metrics.json").read_text(encoding="utf-8"))

WIDTH = 846  # GitHub profile README content width (measured at 1280/1440/1920px); tiles show 1:1
STRUT = 24  # line box height of a GitHub README paragraph (16px * 1.5)
# Tile rows shorter than STRUT after scaling leave a gap. GitHub's column is 846px from 1280px
# viewports up and shrinks to 576px at 1012px (scale 0.68): 24 / 0.68 -> 36px rows.
MIN_ROW_H = 36
MONO_W = 7.224  # monospace advance at 12px (0.602em)

UI = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# Layout (px). Heights are fixed so the page height is computable.
TITLE_H, TITLE_GAP = 39, 8
META_H = 28
FILE_GAP = 14
FHEAD_H = 35  # includes its bottom border
ROW_H = 20
NUM_W = 44
CELL_PAD_L, CELL_PAD_R, SIGN_W = 8, 8, 14
SECTION_GAP = 18
AV = 40
AV_GAP = 12
BOX_X = AV + AV_GAP
CHEAD_H = 38  # includes its bottom border
BODY_PAD = 10
UL_PAD = 22
LI_GAP = 4
LINE_H = 21
MROW1_H = 67  # includes its bottom border
MROW2_H = 57
BTN_PAD_X = 16

FILE_INNER = WIDTH - 2
HALF = (FILE_INNER - 2 * NUM_W) // 2
WRAP = int((HALF - CELL_PAD_L - CELL_PAD_R - SIGN_W) // MONO_W)
LI_X = BOX_X + 1 + 14 + UL_PAD  # x where list item text starts
LI_W = WIDTH - LI_X - 1 - 14

COLOURS = {
    "dark": {
        "bg": "#0d1117", "fg": "#e6edf3", "muted": "#8b949e", "border": "#30363d", "header_bg": "#161b22",
        "hunk": "rgba(56,139,253,0.1)", "del_line": "rgba(248,81,73,0.1)", "del_num": "rgba(248,81,73,0.25)",
        "del_word": "rgba(248,81,73,0.4)", "add_line": "rgba(46,160,67,0.15)", "add_num": "rgba(46,160,67,0.3)",
        "add_word": "rgba(46,160,67,0.4)", "green": "#238636", "link": "#4493f8",
        "branch_bg": "rgba(56,139,253,0.15)", "add_text": "#3fb950", "del_text": "#f85149",
    },
    "light": {
        "bg": "#ffffff", "fg": "#1f2328", "muted": "#59636e", "border": "#d1d9e0", "header_bg": "#f6f8fa",
        "hunk": "#ddf4ff", "del_line": "#ffebe9", "del_num": "#ffd7d5", "del_word": "rgba(255,129,130,0.4)",
        "add_line": "#e6ffec", "add_num": "#ccffd8", "add_word": "#abf2bc", "green": "#1f883d", "link": "#0969da",
        "branch_bg": "#ddf4ff", "add_text": "#1a7f37", "del_text": "#d1242f",
    },
}

PR_ICON = (
    "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177"
    "L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1"
    "v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Z"
    "m0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z"
)
MERGE_ICON = (
    "M5.45 5.154A4.25 4.25 0 0 0 9.25 7.5h1.378a2.251 2.251 0 1 1 0 1.5H9.25A5.734 5.734 0 0 1 5 7.123v3.505"
    "a2.25 2.25 0 1 1-1.5 0V5.372a2.25 2.25 0 1 1 1.95-.218ZM4.25 13.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Z"
    "m8.5-4.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5ZM5 3.25a.75.75 0 1 0 0 .001Z"
)
CHECK_ICON = (
    "M13.78 4.22a.75.75 0 0 1 0 1.06l-7.25 7.25a.75.75 0 0 1-1.06 0L2.22 9.28a.751.751 0 0 1 .018-1.042"
    ".751.751 0 0 1 1.042-.018L6 10.94l6.72-6.72a.75.75 0 0 1 1.06 0Z"
)


@dataclass(frozen=True)
class Tile:
    x: int
    y: int
    w: int
    h: int
    href: str
    alt: str


def text_width(s: str, font: str = "14") -> float:
    """Approximate rendered width of s in the UI font ("14", "14b" bold, "12"), from gen/metrics.json."""
    table = METRICS[font]
    fallback = table["n"]
    return sum(table.get(ch, fallback) for ch in s)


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
    """Split s into rows of at most `width` chars at spaces; returns (start, end) offsets.

    Two-row splits prefer the break right after a comma closest to the middle; otherwise rows are
    balanced (narrowest width with the same row count), so no row is a lone word.
    """
    rows = _greedy(s, width)
    if len(rows) == 1:
        return rows
    if len(rows) == 2:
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


def _wrap_px(words: list[str], first_prefix_w: float, max_w: float) -> list[str]:
    """Greedy word wrap of UI-font text into lines no wider than max_w (first line has a prefix)."""
    lines, cur, cur_w = [], "", first_prefix_w
    for word in words:
        piece = (" " if cur else "") + word
        if cur and cur_w + text_width(piece) > max_w:
            lines.append(cur)
            cur, cur_w = word, text_width(word)
        else:
            cur += piece
            cur_w += text_width(piece)
    lines.append(cur)
    return lines


def _css(c: dict) -> str:
    return f"""
.p{{font:14px/21px {UI};color:{c['fg']};background:{c['bg']}}}
.p *{{box-sizing:border-box}}
.title{{height:{TITLE_H}px;line-height:{TITLE_H}px;font-size:26px;font-weight:400;margin:0 0 {TITLE_GAP}px;white-space:nowrap}}
.num1{{color:{c['muted']}}}
.meta{{height:{META_H}px;display:flex;align-items:center;gap:8px;white-space:nowrap;color:{c['muted']}}}
.meta b{{color:{c['fg']};font-weight:600}}
.pill{{display:inline-flex;align-items:center;gap:4px;height:{META_H}px;background:{c['green']};color:#ffffff;border-radius:14px;padding:0 12px;font-size:13px;font-weight:600}}
.pill svg{{fill:#ffffff}}
.branch{{font:12px/18px {MONO};background:{c['branch_bg']};color:{c['link']};border-radius:6px;padding:1px 6px}}
.file{{margin-top:{FILE_GAP}px;border:1px solid {c['border']};border-radius:6px;background:{c['bg']}}}
.fhead{{height:{FHEAD_H}px;border-radius:5px 5px 0 0;background:{c['header_bg']};border-bottom:1px solid {c['border']};padding:0 12px;font:12px/20px {MONO};display:flex;gap:10px;align-items:center;white-space:nowrap}}
.fhead .a{{color:{c['add_text']}}} .fhead .d{{color:{c['del_text']}}} .fhead .caret{{color:{c['muted']}}}
.blocks{{display:inline-flex;gap:1px}} .blocks i{{width:8px;height:8px;display:inline-block;border-radius:1px}}
.blocks .g{{background:{c['add_text']}}} .blocks .r{{background:{c['del_text']}}} .blocks .x{{background:{c['border']}}}
.split{{display:grid;grid-template-columns:{NUM_W}px {HALF}px {NUM_W}px {HALF}px;font:12px/{ROW_H}px {MONO}}}
.split>div{{height:{ROW_H}px;white-space:pre}}
.bl{{border-bottom-left-radius:5px}} .br{{border-bottom-right-radius:5px}}
.hunk{{grid-column:1 / -1;background:{c['hunk']};color:{c['muted']};padding-left:{NUM_W + CELL_PAD_L}px}}
.n{{text-align:right;padding:0 8px;color:{c['fg']}}}
.t{{padding:0 {CELL_PAD_R}px 0 {CELL_PAD_L}px}}
.sg{{display:inline-block;width:{SIGN_W}px}}
.nd{{background:{c['del_num']}}} .td{{background:{c['del_line']}}}
.na{{background:{c['add_num']};box-shadow:inset 1px 0 {c['border']}}} .ta{{background:{c['add_line']}}}
.td b{{background:{c['del_word']};font-weight:400;border-radius:2px}}
.ta b{{background:{c['add_word']};font-weight:400;border-radius:2px}}
.cmt,.mrg{{display:flex;gap:{AV_GAP}px;margin-top:{SECTION_GAP}px}}
.av{{width:{AV}px;height:{AV}px;border-radius:50%;flex:none;border:1px solid {c['border']}}}
.cbox{{border:1px solid {c['border']};border-radius:6px;flex:1}}
.chead{{height:{CHEAD_H}px;border-radius:5px 5px 0 0;background:{c['header_bg']};border-bottom:1px solid {c['border']};padding:0 14px;display:flex;gap:6px;align-items:center;white-space:nowrap}}
.chead .m{{color:{c['muted']}}}
.tag{{margin-left:auto;border:1px solid {c['border']};border-radius:2em;padding:0 7px;font-size:12px;line-height:18px;color:{c['muted']}}}
.cbody{{padding:{BODY_PAD}px 14px}}
.cbody ul{{margin:{LI_GAP}px 0;padding-left:{UL_PAD}px}} .cbody li{{margin:{LI_GAP}px 0}}
.cbody .l{{height:{LINE_H}px;white-space:nowrap}}
.lk{{color:{c['link']}}}
.mico{{width:{AV}px;height:{AV}px;border-radius:6px;background:{c['green']};display:flex;align-items:center;justify-content:center;flex:none}}
.mico svg,.okc svg{{fill:#ffffff}}
.mbox{{border:1px solid {c['green']};border-radius:6px;flex:1}}
.mrow{{display:flex;gap:12px;align-items:center;padding:0 16px;white-space:nowrap}}
.r1{{height:{MROW1_H}px;border-bottom:1px solid {c['border']}}} .r1 .m{{color:{c['muted']}}}
.r2{{height:{MROW2_H}px;border-radius:0 0 5px 5px;background:{c['header_bg']}}} .r2 .m{{color:{c['muted']}}}
.okc{{width:32px;height:32px;border-radius:50%;background:{c['green']};display:flex;align-items:center;justify-content:center;flex:none}}
.mbtn{{background:{c['green']};color:#ffffff;border-radius:6px;padding:5px {BTN_PAD_X}px;font-weight:600;border:1px solid rgba(240,246,252,0.1)}}
"""


def _icon(path: str) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16"><path d="{path}"/></svg>'


def _diff_rows(pr: dict) -> tuple[str, int]:
    out, rows_total = [], 0
    for i, line in enumerate(pr["lines"], start=1):
        old_segs, new_segs = diff_words(line["old"], line["new"])
        old_rows, new_rows = wrap(line["old"]), wrap(line["new"])
        rows = max(len(old_rows), len(new_rows))
        sides = []
        for text, segs, rws in ((line["old"], old_segs, old_rows), (line["new"], new_segs, new_rows)):
            flags = [c for seg, changed in segs for c in [changed] * len(seg)]
            rendered = []
            for a, b in rws:
                html, k = [], a
                while k < b:
                    e = k
                    while e < b and flags[e] == flags[k]:
                        e += 1
                    chunk = escape(text[k:e])
                    html.append(f"<b>{chunk}</b>" if flags[k] else chunk)
                    k = e
                rendered.append("".join(html))
            sides.append(rendered + [""] * (rows - len(rendered)))
        for r in range(rows):
            num = str(i) if r == 0 else ""
            sign_d, sign_a = ("-", "+") if r == 0 else ("", "")
            out.append(
                f'<div class="n nd">{num}</div><div class="t td"><span class="sg">{sign_d}</span>{sides[0][r]}</div>'
                f'<div class="n na">{num}</div><div class="t ta"><span class="sg">{sign_a}</span>{sides[1][r]}</div>'
            )
        rows_total += rows
    # The file box can't clip its children (that breaks WebKit), so round the bottom corner cells.
    out[-1] = out[-1].replace('class="n nd"', 'class="n nd bl"', 1).replace('class="t ta"', 'class="t ta br"', 1)
    return "".join(out), rows_total


def _avatar_data_uri() -> str:
    return "data:image/jpeg;base64," + base64.b64encode((HERE / "avatar.jpg").read_bytes()).decode()


def _ensure_strut(rows: list[list[Tile]]) -> list[list[Tile]]:
    """Make every tile row at least MIN_ROW_H tall by taking height from the nearest row that can spare it.

    Rows in between just move; the picture is the same page either way, only the clickable
    areas shift by a few pixels.
    """
    hs = [r[0].h for r in rows]
    for i in range(len(hs)):
        need = MIN_ROW_H - hs[i]
        if need <= 0:
            continue
        donors = sorted((j for j in range(len(hs)) if j != i and hs[j] - need >= MIN_ROW_H),
                        key=lambda j: abs(j - i))
        if not donors:
            raise ValueError(f"tile row {i} is {hs[i]}px and no row can spare {need}px")
        hs[donors[0]] -= need
        hs[i] += need
    out, y = [], 0
    for row, h in zip(rows, hs):
        out.append([Tile(t.x, y, t.w, h, t.href, t.alt) for t in row])
        y += h
    return out


def render_page(content: dict, theme: str) -> tuple[str, int, list[list[Tile]]]:
    """Return (xhtml, height, tile_rows) for one theme."""
    c = COLOURS[theme]
    pr, comment, merge = content["pr"], content["comment"], content["merge"]
    n = len(pr["lines"])

    # --- PR header + diff
    diff_html, diff_rows = _diff_rows(pr)
    file_top = TITLE_H + TITLE_GAP + META_H + FILE_GAP
    file_h = 2 + FHEAD_H + ROW_H + diff_rows * ROW_H
    pr_bottom = file_top + file_h
    pr_html = (
        f'<div class="title">{escape(pr["title"])}<span class="num1"> #{escape(str(pr["number"]))}</span></div>'
        f'<div class="meta"><span class="pill">{_icon(PR_ICON)}Open</span>'
        f'<span><b>{escape(pr["author"])}</b> wants to merge into <span class="branch">{escape(pr["base"])}</span>'
        f' from <span class="branch">{escape(pr["head"])}</span></span></div>'
        f'<div class="file"><div class="fhead"><span class="caret">▾</span><span>{escape(pr["file"])}</span>'
        f'<span class="a">+{n}</span><span class="d">−{n}</span>'
        f'<span class="blocks"><i class="g"></i><i class="g"></i><i class="r"></i><i class="r"></i><i class="x"></i></span></div>'
        f'<div class="split"><div class="hunk">@@ -1,{n} +1,{n} @@ {escape(pr["hunk"])}</div>{diff_html}</div></div>'
    )

    # --- Comment
    cmt_top = pr_bottom + SECTION_GAP
    body_top = cmt_top + 1 + CHEAD_H
    items, bands = [], []  # bands: (height, [(x_end, href, alt), ...]) top to bottom inside the comment body
    y_cursor = body_top + BODY_PAD + LI_GAP
    for idx, p in enumerate(comment["projects"]):
        name_w = text_width(p["name"], "14b") + text_width(": ")
        lines = _wrap_px(p["blurb"].split(), name_w, LI_W)
        first = f'<span class="lk"><b>{escape(p["name"])}</b></span>: {escape(lines[0])}'
        line_divs = [first] + [escape(l) for l in lines[1:]]
        seps = " · "
        placing = f'{p["medal"]} {escape(p["placing"])}' + "".join(
            f'{seps}<span class="lk">{escape(link["label"])}</span>' for link in p["links"])
        items.append("<li>" + "".join(f'<div class="l">{d}</div>' for d in line_divs + [placing]) + "</li>")

        # One tile row per project, cut into columns at the middle of each " · " on the placing
        # line: the first column (name, placing text) links to the project, the rest to its proof.
        x = LI_X + text_width(f'{p["medal"]} {p["placing"]}')
        segments, label = [], f'{p["name"]}: {p["blurb"]} {p["placing"]}'
        start_href = p["url"]
        for link in p["links"]:
            dot_mid = round(x + text_width(" ") + text_width("·") / 2)
            segments.append((dot_mid, start_href, label))
            start_href, label = link["url"], f'{p["name"]}: {link["label"]}'
            x += text_width(seps) + text_width(link["label"])
        segments.append((WIDTH, start_href, label))
        last = idx == len(comment["projects"]) - 1
        tail = LI_GAP + (BODY_PAD + 1 + SECTION_GAP // 2 if last else 0)
        bands.append((len(lines) * LINE_H + LINE_H + tail, segments))
        y_cursor += len(lines) * LINE_H + LINE_H + LI_GAP
    cmt_h = 1 + CHEAD_H + BODY_PAD + LI_GAP + sum(h for h, _ in bands) - (BODY_PAD + 1 + SECTION_GAP // 2) + BODY_PAD + 1
    cmt_html = (
        f'<div class="cmt"><img class="av" src="{_avatar_data_uri()}" alt=""/>'
        f'<div class="cbox"><div class="chead"><b>{escape(comment["author"])}</b><span class="m">commented</span>'
        f'<span class="tag">Author</span></div><div class="cbody"><ul>{"".join(items)}</ul></div></div></div>'
    )

    # --- Merge box
    merge_top = cmt_top + cmt_h + SECTION_GAP
    btn_w = text_width(merge["button"], "14b") + 2 * BTN_PAD_X + 2
    btn_right = BOX_X + 1 + 16 + btn_w
    mrg_html = (
        f'<div class="mrg"><div class="mico">{_icon(MERGE_ICON)}</div><div class="mbox">'
        f'<div class="mrow r1"><span class="okc">{_icon(CHECK_ICON)}</span><div>'
        f'<div><b>{escape(merge["status_title"])}</b></div><div class="m">'
        f'{escape(merge["status_sub"])}</div></div></div>'
        f'<div class="mrow r2"><span class="mbtn">{escape(merge["button"])}</span>'
        f'<span class="m">{escape(merge["linkedin_before"])}<span class="lk">{escape(merge["linkedin_text"])}</span>'
        f'{escape(merge["linkedin_after"])}</span></div></div></div>'
    )
    height = merge_top + 2 + MROW1_H + MROW2_H

    # --- Tiles
    rows: list[list[Tile]] = []

    def add_row(y: int, h: int, segments: list[tuple[int, str, str]]):
        x, row = 0, []
        for x_end, href, alt in segments:
            row.append(Tile(x, y, int(x_end) - x, h, href, alt))
            x = int(x_end)
        rows.append(row)

    half_gap = SECTION_GAP // 2
    pr_tile_h = cmt_top - half_gap
    add_row(0, pr_tile_h, [(WIDTH, "https://github.com/sztok7/sztok7",
                             f"{pr['title']}: {pr['hunk']}. " + "; ".join(l["new"] for l in pr["lines"]))])
    head_h = body_top + BODY_PAD + LI_GAP - pr_tile_h
    add_row(pr_tile_h, head_h, [(WIDTH, f"https://github.com/{comment['author']}", f"{comment['author']} commented")])
    y = pr_tile_h + head_h
    for h, segments in bands:
        add_row(y, h, segments)
        y += h
    add_row(y, merge_top + 1 + MROW1_H - y, [(WIDTH, merge["mailto"], f"{merge['status_title']}. {merge['button']}")])
    y = merge_top + 1 + MROW1_H
    linkedin_line = merge["linkedin_before"] + merge["linkedin_text"] + merge["linkedin_after"]
    add_row(y, height - y, [(round(btn_right + AV_GAP / 2), merge["mailto"], merge["button"]),
                            (WIDTH, merge["linkedin"], linkedin_line)])
    rows = _ensure_strut(rows)

    html = (
        f'<div xmlns="http://www.w3.org/1999/xhtml" class="p" style="width:{WIDTH}px;height:{height}px">'
        f"<style>{_css(c)}</style>{pr_html}{cmt_html}{mrg_html}</div>"
    )
    return html, height, rows
