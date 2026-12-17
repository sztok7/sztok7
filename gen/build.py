"""Build README.md and assets/tiles/*.svg from content.json.

Usage (from the repo root): python3 -m gen.build
"""
import json
import shutil
import sys
from pathlib import Path

from gen.page import WIDTH, render_page
from gen.tile import Tile
from gen.readme import BLANK, FULL, render_readme, tile_name
from gen.tiles import tile_svg

ROOT = Path(__file__).resolve().parent.parent


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path


def build(content_path: Path, out_dir: Path) -> list[Path]:
    content = json.loads(Path(content_path).read_text(encoding="utf-8"))
    out_dir = Path(out_dir)
    tiles_dir = out_dir / "assets" / "tiles"
    if tiles_dir.exists():
        shutil.rmtree(tiles_dir)  # tile count can change with the content
    written = [_write(out_dir / "README.md", render_readme(content))]
    written.append(_write(out_dir / BLANK, f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="1" '
                                           f'viewBox="0 0 {WIDTH} 1"></svg>\n'))
    for theme in ("dark", "light"):
        html, height, rows = render_page(content, theme)
        whole = Tile(0, 0, WIDTH, height, "", "docs: about me")  # small screens: the whole page in one image
        written.append(_write(out_dir / f"{FULL}-{theme}.svg", tile_svg(html, WIDTH, height, whole)))
        for r, row in enumerate(rows):
            for c, tile in enumerate(row):
                written.append(_write(out_dir / f"{tile_name(r, c)}-{theme}.svg", tile_svg(html, WIDTH, height, tile)))
    return sorted(written)


if __name__ == "__main__":
    for path in build(ROOT / "content.json", ROOT):
        print(path.relative_to(ROOT))
    sys.exit(0)
