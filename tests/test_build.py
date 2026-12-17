import json
import re
import tempfile
import unittest
from pathlib import Path

from gen.build import build
from gen.readme import render_readme

ROOT = Path(__file__).resolve().parent.parent
CONTENT = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.readme = render_readme(CONTENT)

    def assert_in_order(self, text, *parts):
        pos = 0
        for part in parts:
            found = text.find(part, pos)
            self.assertNotEqual(found, -1, f"{part!r} missing or out of order")
            pos = found + len(part)

    def test_picture_light_default(self):
        for name in ("pr", "merge"):
            self.assert_in_order(
                self.readme,
                "<picture>",
                f'<source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">',
                f'<img src="assets/{name}-light.svg"',
            )

    def test_merge_links_to_mailto(self):
        self.assert_in_order(
            self.readme,
            '<a href="mailto:filip.stokovic@gmail.com?subject=Merging%20sztok7%3Aboth-halves">',
            "<picture>",
            "assets/merge-light.svg",
            "</picture>",
            "</a>",
        )

    def test_urls_verbatim(self):
        urls = [CONTENT["merge"]["linkedin"]]
        for project in CONTENT["comment"]["projects"]:
            urls.append(project["url"])
            urls += [link["url"] for link in project["links"]]
        self.assertEqual(len(urls), 6)
        for url in urls:
            self.assertIn(url, self.readme)

    def test_no_stripped_markup(self):
        for bad in ("style=", "<style", "<script"):
            self.assertNotIn(bad, self.readme)

    def test_comment_copy(self):
        for value in ("1st place, Social Technologies track, ETHBerlin04",
                      "2nd place, Walletless Onboarding track, Flow Hackathon",
                      "winner announcement", "submission with placing", CONTENT["comment"]["avatar"]):
            self.assertIn(value, self.readme)
        self.assertNotIn("For the side projects", self.readme)

    def test_alt_text(self):
        imgs = re.findall(r"<img [^>]*>", self.readme)
        self.assertTrue(imgs)
        for img in imgs:
            self.assertRegex(img, r'alt="[^"]+"')
        pr_img = next(i for i in imgs if "assets/pr-light.svg" in i)
        for line in CONTENT["pr"]["lines"]:
            self.assertIn(line["new"].replace("&", "&amp;").replace("'", "&#x27;"), pr_img)

    def test_build_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            first = {p.name: p.read_bytes() for p in build(ROOT / "content.json", out)}
            second = {p.name: p.read_bytes() for p in build(ROOT / "content.json", out)}
        self.assertEqual(sorted(first), ["README.md", "merge-dark.svg", "merge-light.svg", "pr-dark.svg", "pr-light.svg"])
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
