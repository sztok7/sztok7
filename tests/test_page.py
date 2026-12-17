import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from gen.page import MIN_ROW_H, STRUT, WIDTH, render_page, text_width, wrap

ROOT = Path(__file__).resolve().parent.parent
CONTENT = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
XHTML = "{http://www.w3.org/1999/xhtml}"


def page_text(html: str) -> str:
    return " ".join("".join(ET.fromstring(html).itertext()).split())


class PageTest(unittest.TestCase):
    def setUp(self):
        self.html, self.height, self.rows = render_page(CONTENT, "dark")

    def test_page_matches_github_readme_column(self):
        # Measured on github.com profiles at 1280/1440/1920px: the README content box is 846px.
        # At exactly that width the tiles render 1:1, so tile seams never anti-alias differently.
        self.assertEqual(WIDTH, 846)

    def test_page_is_xhtml_of_fixed_size(self):
        root = ET.fromstring(self.html)
        self.assertEqual(root.tag, f"{XHTML}div")
        self.assertIn(f"width:{WIDTH}px", root.get("style"))
        self.assertIn(f"height:{self.height}px", root.get("style"))

    def test_tiles_cover_the_page_exactly(self):
        y = 0
        for row in self.rows:
            x = 0
            for tile in row:
                self.assertEqual((tile.x, tile.y), (x, y))
                self.assertEqual(tile.h, row[0].h)
                x += tile.w
            self.assertEqual(x, WIDTH)
            y += row[0].h
        self.assertEqual(y, self.height)

    def test_tiles_stay_taller_than_a_text_line_on_small_laptops(self):
        # A tile row shorter than the paragraph's 24px line box leaves a gap under it. Between
        # 1012px and 1279px viewports GitHub's column shrinks to 576px (scale 0.68), so rows
        # need 24 / 0.68 = 36px. Narrower screens get the single-image fallback.
        self.assertGreaterEqual(MIN_ROW_H * 576 / WIDTH, STRUT)
        for row in self.rows:
            self.assertGreaterEqual(row[0].h, MIN_ROW_H)

    def test_every_link_has_a_tile(self):
        hrefs = {tile.href for row in self.rows for tile in row}
        merge = CONTENT["merge"]
        self.assertIn(merge["mailto"], hrefs)
        self.assertIn(merge["linkedin"], hrefs)
        for project in CONTENT["comment"]["projects"]:
            self.assertIn(project["url"], hrefs)
            for link in project["links"]:
                self.assertIn(link["url"], hrefs)

    def test_link_tiles_sit_over_their_link_text(self):
        # "submission" starts after the 🏆 placing text and " · ".
        p = CONTENT["comment"]["projects"][0]
        sub = next(t for row in self.rows for t in row if t.href == p["links"][0]["url"])
        self.assertLess(sub.w, 140)
        self.assertGreater(sub.x, 300)

    def test_each_project_is_one_tile_row_repo_first_then_proof_links(self):
        for p in CONTENT["comment"]["projects"]:
            row = next(r for r in self.rows if r[0].href == p["url"])
            self.assertEqual([t.href for t in row], [p["url"]] + [l["url"] for l in p["links"]])

    def test_copy_present(self):
        text = page_text(self.html)
        for line in CONTENT["pr"]["lines"]:
            for side in ("old", "new"):
                for word in line[side].split():
                    self.assertIn(word, text)
        for p in CONTENT["comment"]["projects"]:
            self.assertIn(p["placing"], text)
            self.assertIn(p["name"], text)
        for key in ("status_title", "status_sub", "button", "linkedin_text"):
            self.assertIn(CONTENT["merge"][key], text)
        for value in ("docs: about me", "#1", "Open", "sztok7:both-halves", "about/filip.md",
                      "@@ -1,11 +1,11 @@ who am I", "commented", "Author"):
            self.assertIn(value, text)

    def test_changed_words_are_highlighted(self):
        self.assertIn("cognitive <b>leverage</b>", self.html)
        self.assertIn("manager <b>&amp;&amp;</b> engineer", self.html)

    def test_no_css_that_breaks_webkit_scaling(self):
        # WebKit doesn't scale or offset foreignObject content that gets its own layer, so a
        # Safari visitor on any screen narrower than 846px saw an unscaled, clipped page.
        self.assertNotIn("overflow:hidden", self.html)
        self.assertNotIn("position:", self.html)

    def test_no_external_resources(self):
        # GitHub serves the SVGs as images: anything external would be blocked.
        self.assertNotIn('src="http', self.html)
        self.assertNotIn("url(http", self.html)
        self.assertIn('src="data:image/jpeg;base64,', self.html)

    def test_light_theme_differs(self):
        light, _, _ = render_page(CONTENT, "light")
        self.assertIn("#ffffff", light)
        self.assertNotEqual(light, self.html)


class WrapTest(unittest.TestCase):
    def test_wrap_is_balanced_no_orphans(self):
        line = "quality: not negotiable, I'll stay late before I lower the bar"
        rows = wrap(line, 46)
        self.assertEqual([line[a:b] for a, b in rows], ["quality: not negotiable,", "I'll stay late before I lower the bar"])

    def test_wrap_hard_breaks_unbroken_word(self):
        word = "x" * 120
        rows = wrap(word, 50)
        self.assertEqual("".join(word[a:b] for a, b in rows), word)
        self.assertTrue(all(b - a <= 50 for a, b in rows))

    def test_text_width_uses_metrics(self):
        self.assertGreater(text_width("Merge pull request", "14b"), text_width("Merge pull request", "14"))
        self.assertAlmostEqual(text_width("ab", "14"), text_width("a", "14") + text_width("b", "14"))


if __name__ == "__main__":
    unittest.main()
