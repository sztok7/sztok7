import unittest
import xml.etree.ElementTree as ET

from gen.page import Tile
from gen.tiles import tile_svg

SVG = "{http://www.w3.org/2000/svg}"
PAGE = '<div xmlns="http://www.w3.org/1999/xhtml" style="width:780px;height:300px">hi &amp; bye</div>'


class TileSvgTest(unittest.TestCase):
    def test_window_onto_full_page(self):
        svg = ET.fromstring(tile_svg(PAGE, 780, 300, Tile(120, 40, 200, 30, "https://x", "alt & text")))
        self.assertEqual((svg.get("width"), svg.get("height")), ("200", "30"))
        # Offset the foreignObject, not the viewBox: WebKit ignores viewBox offsets for
        # foreignObject content that has its own layers (overflow:hidden, position).
        self.assertEqual(svg.get("viewBox"), "0 0 200 30")
        # WebKit can size a tile a pixel off its aspect ratio; the default "meet" would then shrink
        # and centre the content (a 7px inset on the 846x62 header tile). Fill the box instead.
        self.assertEqual(svg.get("preserveAspectRatio"), "none")
        fo = svg.find(f"{SVG}foreignObject")
        self.assertEqual((fo.get("x"), fo.get("y")), ("-120", "-40"))
        self.assertEqual((fo.get("width"), fo.get("height")), ("780", "300"))
        self.assertEqual(svg.find(f"{SVG}title").text, "alt & text")
        self.assertIn("hi & bye", "".join(fo.itertext()))


if __name__ == "__main__":
    unittest.main()
