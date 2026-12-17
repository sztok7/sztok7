import json
import re
import tempfile
import unittest
from pathlib import Path

from gen.build import build
from gen.layout import DEAD
from gen.page import render_page
from gen.readme import render_readme

ROOT = Path(__file__).resolve().parent.parent
CONTENT = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))


class ReadmeTest(unittest.TestCase):
    def setUp(self):
        self.readme = render_readme(CONTENT)
        _, _, self.rows = render_page(CONTENT, "light")

    def test_grid_is_one_paragraph_on_one_line(self):
        body = self.readme.strip()
        self.assertTrue(body.startswith("<p>") and body.endswith("</p>"))
        self.assertNotIn("\n", body)
        self.assertNotIn("> <", body)
        self.assertEqual(body.count("<br>"), len(self.rows) - 1)

    def test_every_tile_is_a_linked_themed_picture_with_a_small_screen_fallback(self):
        tiles = re.findall(
            r'(?:<a href="([^"]+)">)?<picture>'
            r'<source media="\(max-width: 1279px\) and \(prefers-color-scheme:dark\)" srcset="([^"]+)">'
            r'<source media="\(max-width: 1279px\)" srcset="([^"]+)">'
            r'<source media="\(prefers-color-scheme: dark\)" srcset="([^"]+)">'
            r'<img src="([^"]+)" align="top" width="([^"]+)%" alt="([^"]*)"></picture>(?:</a>)?',
            self.readme)
        flat = [t for row in self.rows for t in row]
        self.assertEqual(len(tiles), len(flat))
        for i, ((href, small_dark, small_light, dark, light, _, _), tile) in enumerate(zip(tiles, flat)):
            # Empty space isn't a link at all: GitHub leaves a <picture> without a link alone
            # (a bare <img> would get wrapped in a link to the image file).
            self.assertEqual(href.replace("&amp;", "&"), "" if tile.href == DEAD else tile.href)
            self.assertTrue(dark.endswith("-dark.svg") and light.endswith("-light.svg"))
            self.assertEqual(dark.replace("-dark.svg", ""), light.replace("-light.svg", ""))
            # Under 1280px GitHub's column is narrower than the page, tile rows would shrink below
            # the 24px text line and gap: the first tile shows the whole page, the rest go blank.
            if i == 0:
                self.assertEqual((small_dark, small_light), ("assets/tiles/full-dark.svg", "assets/tiles/full-light.svg"))
            else:
                self.assertEqual((small_dark, small_light), ("assets/tiles/blank.svg", "assets/tiles/blank.svg"))

    def test_small_screen_queries_are_invisible_to_githubs_theme_script(self):
        # GitHub's <themed-picture> runs e.match("(prefers-color-scheme: dark)") on every source and
        # forces matches to "always"/"never" when the GitHub theme is set explicitly. That put the
        # small-screen image on the desktop profile. Only the plain desktop query may match it;
        # the small-screen ones use the equivalent no-space spelling, which it doesn't match.
        theme_regex = re.compile("(prefers-color-scheme: dark)")
        for media in re.findall(r'media="([^"]+)"', self.readme):
            self.assertIn(media, {"(prefers-color-scheme: dark)", "(max-width: 1279px)",
                                  "(max-width: 1279px) and (prefers-color-scheme:dark)"})
            if "max-width" in media:
                self.assertIsNone(theme_regex.search(media), media)

    def test_merge_button_emails_without_a_preset_subject(self):
        self.assertIn('<a href="mailto:filip.stokovic@gmail.com">', self.readme)
        self.assertNotIn("subject=", self.readme)

    def test_profile_links_stay_links(self):
        # The avatar and the name link to the profile; empty space links nowhere. Both must hold.
        hrefs = re.findall(r'<a href="([^"]+)">', self.readme)
        self.assertEqual(hrefs.count("https://github.com/sztok7"), 2)
        self.assertEqual(len(hrefs), 9)

    def test_tile_percentages_resolve_to_whole_pixels(self):
        # Browsers resolve % widths by flooring to sub-pixel units; a width even 1/64px short
        # gets the image resampled and the seam shows. Each % must land on, or just over, w.
        rows = self.readme.strip()[3:-4].split("<br>")
        self.assertEqual(len(rows), len(self.rows))
        for row_html, row in zip(rows, self.rows):
            pcts = [float(w) for w in re.findall(r'width="([0-9.]+)%"', row_html)]
            for pct, tile in zip(pcts, row):
                px = pct * 846 / 100
                self.assertGreaterEqual(px, tile.w)
                self.assertLess(px - tile.w, 0.001)
            self.assertLess(sum(pcts) * 846 / 100 - 846, 0.005)

    def test_urls_verbatim(self):
        urls = [CONTENT["merge"]["linkedin"], CONTENT["merge"]["mailto"]]
        for project in CONTENT["comment"]["projects"]:
            urls.append(project["url"])
            urls += [link["url"] for link in project["links"]]
        for url in urls:
            self.assertIn(f'href="{url}"', self.readme)

    def test_no_stripped_markup(self):
        for bad in ("style=", "<style", "<script"):
            self.assertNotIn(bad, self.readme)

    def test_alt_text_carries_the_content(self):
        alts = " ".join(re.findall(r'alt="([^"]*)"', self.readme))
        for line in CONTENT["pr"]["lines"]:
            self.assertIn(line["new"].replace("&", "&amp;").replace("'", "&#x27;"), alts)
        self.assertIn("1st place, Social Technologies track, ETHBerlin04", alts)


class BuildTest(unittest.TestCase):
    def test_build_idempotent_and_complete(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            first = {p.relative_to(out).as_posix(): p.read_bytes() for p in build(ROOT / "content.json", out)}
            second = {p.relative_to(out).as_posix(): p.read_bytes() for p in build(ROOT / "content.json", out)}
            readme = (out / "README.md").read_text(encoding="utf-8")
            for src in re.findall(r'(?:srcset|src)="(assets/[^"]+)"', readme):
                self.assertTrue((out / src).is_file(), src)
        self.assertEqual(first, second)
        self.assertIn("README.md", first)


if __name__ == "__main__":
    unittest.main()
