import unittest
import xml.etree.ElementTree as ET

from gen.merge_svg import render_merge_svg
from gen.theme import THEMES

SVG = "{http://www.w3.org/2000/svg}"

MERGE = {
    "status_title": "This branch has no conflicts with the base branch",
    "status_sub": "Merging can be performed automatically.",
    "button": "Merge pull request",
}


def joined(svg: str) -> str:
    return " ".join("".join(t.itertext()) for t in ET.fromstring(svg).iter(f"{SVG}text"))


class MergeSvgTest(unittest.TestCase):
    def test_parses_as_xml(self):
        for theme in ("dark", "light"):
            ET.fromstring(render_merge_svg(MERGE, theme))

    def test_copy_present(self):
        text = joined(render_merge_svg(MERGE, "dark"))
        for value in MERGE.values():
            self.assertIn(value, text)

    def test_button_is_green(self):
        for theme in ("dark", "light"):
            fills = {r.get("fill") for r in ET.fromstring(render_merge_svg(MERGE, theme)).iter(f"{SVG}rect")}
            self.assertIn(THEMES[theme]["green_btn"], fills)


if __name__ == "__main__":
    unittest.main()
