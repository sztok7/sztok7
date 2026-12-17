import unittest
import xml.etree.ElementTree as ET

from gen.merge_svg import SPLIT, render_merge_svgs
from gen.pr_svg import WIDTH
from gen.theme import THEMES

SVG = "{http://www.w3.org/2000/svg}"

MERGE = {
    "status_title": "This branch has no conflicts with the base branch",
    "status_sub": "Merging can be performed automatically.",
    "button": "Merge pull request",
    "linkedin_before": "You can also ",
    "linkedin_text": "review this on LinkedIn",
    "linkedin_after": ".",
}


def joined(svg: str) -> str:
    return " ".join("".join(t.itertext()) for t in ET.fromstring(svg).iter(f"{SVG}text"))


class MergeSvgTest(unittest.TestCase):
    def test_parses_as_xml(self):
        for theme in ("dark", "light"):
            for svg in render_merge_svgs(MERGE, theme):
                ET.fromstring(svg)

    def test_left_has_status_and_button(self):
        left, _ = render_merge_svgs(MERGE, "dark")
        text = joined(left)
        for key in ("status_title", "status_sub", "button"):
            self.assertIn(MERGE[key], text)
        self.assertNotIn("LinkedIn", text)

    def test_right_has_linkedin_line_only(self):
        _, right = render_merge_svgs(MERGE, "dark")
        text = "".join("".join(t.itertext()) for t in ET.fromstring(right).iter(f"{SVG}text"))
        self.assertEqual(text, "You can also review this on LinkedIn.")

    def test_halves_tile_the_full_width_at_equal_height(self):
        left, right = (ET.fromstring(s) for s in render_merge_svgs(MERGE, "light"))
        self.assertEqual(int(left.get("width")), SPLIT)
        self.assertEqual(int(left.get("width")) + int(right.get("width")), WIDTH)
        self.assertEqual(left.get("height"), right.get("height"))

    def test_status_text_stays_left_of_the_seam(self):
        left, _ = render_merge_svgs(MERGE, "dark")
        for t in ET.fromstring(left).iter(f"{SVG}text"):
            self.assertLessEqual(float(t.get("x")) + float(t.get("textLength")), SPLIT - 8)

    def test_button_is_green(self):
        for theme in ("dark", "light"):
            left, _ = render_merge_svgs(MERGE, theme)
            fills = {r.get("fill") for r in ET.fromstring(left).iter(f"{SVG}rect")}
            self.assertIn(THEMES[theme]["green_btn"], fills)


if __name__ == "__main__":
    unittest.main()
