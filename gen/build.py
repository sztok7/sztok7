"""Build README.md and assets/*.svg from content.json.

Usage (from the repo root): python3 -m gen.build
"""
import json
import sys
from pathlib import Path

from gen.merge_svg import render_merge_svgs
from gen.pr_svg import render_pr_svg
from gen.readme import render_readme

ROOT = Path(__file__).resolve().parent.parent


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path


def build(content_path: Path, out_dir: Path) -> list[Path]:
    content = json.loads(Path(content_path).read_text(encoding="utf-8"))
    out_dir = Path(out_dir)
    written = [_write(out_dir / "README.md", render_readme(content))]
    for theme in ("dark", "light"):
        written.append(_write(out_dir / "assets" / f"pr-{theme}.svg", render_pr_svg(content["pr"], theme)))
        left, right = render_merge_svgs(content["merge"], theme)
        written.append(_write(out_dir / "assets" / f"merge-left-{theme}.svg", left))
        written.append(_write(out_dir / "assets" / f"merge-right-{theme}.svg", right))
    return sorted(written, key=lambda p: p.name)


if __name__ == "__main__":
    for path in build(ROOT / "content.json", ROOT):
        print(path.relative_to(ROOT))
    sys.exit(0)
