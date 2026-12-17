import unittest

from gen.layout import DEAD, Rect, layout_tiles

W, H = 846, 300


def tiles_of(rows):
    return [t for row in rows for t in row]


class LayoutTest(unittest.TestCase):
    def check_cover(self, rows, height=H):
        y = 0
        for row in rows:
            x = 0
            for t in row:
                self.assertEqual((t.x, t.y, t.h), (x, y, row[0].h))
                x += t.w
            self.assertEqual(x, W)
            y += row[0].h
        self.assertEqual(y, height)

    def test_single_link_gets_a_tight_tile_and_dead_space_around_it(self):
        rows = layout_tiles(W, H, [Rect(100, 150, 180, 171, "https://a", "a")], [])
        self.check_cover(rows)
        link = next(t for t in tiles_of(rows) if t.href == "https://a")
        # 2px horizontal padding, vertical grown to the 24px minimum around the 21px text.
        self.assertEqual((link.x, link.w), (98, 84))
        self.assertLessEqual(link.y, 150)
        self.assertGreaterEqual(link.y + link.h, 171)
        self.assertEqual(link.h, 24)
        self.assertTrue(all(t.href == DEAD for t in tiles_of(rows) if t is not link))

    def test_every_row_is_at_least_24px(self):
        rects = [Rect(10, 40, 60, 61, "https://a", "a"), Rect(10, 82, 60, 103, "https://b", "b"),
                 Rect(10, 103, 60, 124, "https://c", "c")]
        rows = layout_tiles(W, H, rects, [])
        self.check_cover(rows)
        self.assertTrue(all(r[0].h >= 24 for r in rows))

    def test_adjacent_link_lines_get_their_own_rows(self):
        # Two 21px lines touching: each still gets its own row, borrowing space outside the pair.
        rects = [Rect(10, 100, 60, 121, "https://a", "a"), Rect(300, 121, 400, 142, "https://b", "b")]
        rows = layout_tiles(W, H, rects, [])
        self.check_cover(rows)
        row_a = next(r for r in rows if any(t.href == "https://a" for t in r))
        row_b = next(r for r in rows if any(t.href == "https://b" for t in r))
        self.assertIsNot(row_a, row_b)
        a = next(t for t in row_a if t.href == "https://a")
        b = next(t for t in row_b if t.href == "https://b")
        self.assertLessEqual(a.y, 100)
        self.assertGreaterEqual(a.y + a.h, 121)
        self.assertLessEqual(b.y, 121)
        self.assertGreaterEqual(b.y + b.h, 142)

    def test_short_gap_goes_to_the_row_whose_links_dont_cover_its_text(self):
        # Link at the left on line 1, dead text at the left on line 2, links at the right on line 3:
        # line 2 must join line 3's row so clicking its text doesn't open line 1's link.
        rects = [Rect(90, 100, 190, 121, "https://name", "n"), Rect(500, 142, 580, 163, "https://sub", "s")]
        lines = [Rect(90, 121, 180, 142, "", "")]
        rows = layout_tiles(W, H, rects, lines)
        self.check_cover(rows)
        name = next(t for t in tiles_of(rows) if t.href == "https://name")
        self.assertLessEqual(name.y + name.h, 124)

    def test_row_that_cannot_borrow_takes_the_whole_gap_whose_text_it_does_not_cover(self):
        # The real comment: name (left), "contributors." (left, 25px strip), placing links (right),
        # 8px gap, next name. The placing row can't borrow 3px without leaving a strip under 24px,
        # so it takes the whole "contributors." strip (its links sit to the right of that text).
        rects = [Rect(89, 499, 182, 516, "https://name", "n"), Rect(441, 541, 514, 558, "https://sub", "s"),
                 Rect(525, 541, 668, 558, "https://win", "w"), Rect(89, 566, 176, 583, "https://n2", "n2"),
                 Rect(486, 587, 640, 604, "https://dev", "d")]
        lines = [Rect(89, 520, 172, 537, "", "")]
        rows = layout_tiles(W, 700, rects, lines)
        self.check_cover(rows, 700)
        self.assertTrue(all(r[0].h >= 24 for r in rows))
        name = next(t for row in rows for t in row if t.href == "https://name")
        self.assertLessEqual(name.y + name.h, 520)

    def test_links_sharing_a_line_share_a_row(self):
        rects = [Rect(400, 100, 480, 121, "https://s", "s"), Rect(490, 100, 640, 121, "https://w", "w")]
        rows = layout_tiles(W, H, rects, [])
        row = next(r for r in rows if any(t.href == "https://s" for t in r))
        self.assertEqual([t.href for t in row], [DEAD, "https://s", DEAD, "https://w", DEAD])

    def test_overlapping_links_on_one_row_are_rejected(self):
        with self.assertRaises(ValueError):
            layout_tiles(W, H, [Rect(100, 100, 200, 121, "https://a", "a"), Rect(150, 100, 250, 121, "https://b", "b")], [])


if __name__ == "__main__":
    unittest.main()
