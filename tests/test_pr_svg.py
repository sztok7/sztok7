import unittest
import xml.etree.ElementTree as ET

from gen.pr_svg import CHAR_W, MID, ROW_H, WIDTH, render_pr_svg
from gen.theme import THEMES
from tests.test_worddiff import SPEC_LINES

SVG = "{http://www.w3.org/2000/svg}"

PR = {
    "title": "docs: about me",
    "number": 1,
    "author": "sztok7",
    "base": "main",
    "head": "sztok7:both-halves",
    "file": "about/filip.md",
    "hunk": "who am I",
    "lines": [{"old": o, "new": n} for o, n in SPEC_LINES],
}


def texts(svg: str) -> list[ET.Element]:
    return ET.fromstring(svg).iter(f"{SVG}text")


def joined(svg: str) -> str:
    return " ".join("".join(t.itertext()) for t in texts(svg))


class PrSvgTest(unittest.TestCase):
    def test_parses_as_xml(self):
        for theme in ("dark", "light"):
            ET.fromstring(render_pr_svg(PR, theme))

    def test_special_chars_survive(self):
        text = joined(render_pr_svg(PR, "dark"))
        self.assertIn("manager || engineer", text)
        self.assertIn("manager && engineer", text)
        self.assertIn("I'll stay late", text)

    def test_every_line_present(self):
        text = joined(render_pr_svg(PR, "dark"))
        for old, new in SPEC_LINES:
            self.assertIn(old, text)
            self.assertIn(new, text)

    def test_long_line_wraps_not_clips(self):
        long_new = " ".join(["leverage"] * 16)  # 143 chars
        pr = dict(PR, lines=[{"old": "AI: cognitive surrender", "new": long_new}])
        svg = render_pr_svg(pr, "light")
        for t in texts(svg):
            if t.get("class") != "code":
                continue
            x = float(t.get("x"))
            right = MID if x < MID else WIDTH
            self.assertLessEqual(x + len("".join(t.itertext())) * CHAR_W, right)
        self.assertIn(long_new, joined(svg))
        root = ET.fromstring(svg)
        row = next(g for g in root.iter(f"{SVG}g") if g.get("class") == "row")
        self.assertGreater(int(row.get("rows")), 1)
        heights = {r.get("height") for r in row.iter(f"{SVG}rect") if r.get("class") in ("del-line", "add-line")}
        self.assertEqual(heights, {str(int(row.get("rows")) * ROW_H)})

    def test_header_values(self):
        text = joined(render_pr_svg(PR, "dark"))
        for value in ("docs: about me", "#1", "Open", "sztok7:both-halves", "about/filip.md",
                      "+11", "−11", "@@ -1,11 +1,11 @@ who am I"):
            self.assertIn(value, text)

    def test_theme_colours_used(self):
        for theme in ("dark", "light"):
            first_rect = next(ET.fromstring(render_pr_svg(PR, theme)).iter(f"{SVG}rect"))
            self.assertEqual(first_rect.get("fill"), THEMES[theme]["bg"])


if __name__ == "__main__":
    unittest.main()
