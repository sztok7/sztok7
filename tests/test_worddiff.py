import unittest

from gen.worddiff import diff_words

SPEC_LINES = [
    ("role: manager || engineer", "role: manager && engineer"),
    ("stack: frontend or backend, pick one", "stack: whatever the client and the team need"),
    ("quality: negotiable when the deadline is close", "quality: not negotiable, I'll stay late before I lower the bar"),
    ("AI: cognitive surrender", "AI: cognitive leverage"),
    ("tests: when there's time", "tests: failing first, then the fix"),
    ("specs: thrown over the wall to engineering", "specs: worked out with the client, then built"),
    ("UX: the designer's problem", "UX: wallet flows people get through on the first try"),
    ("hiring: fill the seat fast", "hiring: take the time, the team lives with the choice"),
    ("feedback: saved for the performance review", "feedback: early, often, and in private"),
    ("edge cases: rare, so they can wait", "edge cases: rare, so nobody else will catch them"),
    ("side projects: graveyard of half-finished repos", "side projects: finished, and two won prizes"),
]


def changed(segs):
    return [text for text, is_changed in segs if is_changed]


class WordDiffTest(unittest.TestCase):
    def test_round_trip(self):
        for old, new in SPEC_LINES:
            old_segs, new_segs = diff_words(old, new)
            self.assertEqual("".join(t for t, _ in old_segs), old)
            self.assertEqual("".join(t for t, _ in new_segs), new)

    def test_shared_word_inside_hyphen_stays_plain(self):
        old, new = diff_words(
            "side projects: graveyard of half-finished repos",
            "side projects: finished, and two won prizes",
        )
        self.assertIn("finished", [t.strip() for t, c in old if not c])
        self.assertTrue(any("finished" in t for t, c in new if not c))
        self.assertEqual(changed(old), ["graveyard of half-", "repos"])

    def test_single_word_swap(self):
        old, new = diff_words("AI: cognitive surrender", "AI: cognitive leverage")
        self.assertEqual(changed(old), ["surrender"])
        self.assertEqual(changed(new), ["leverage"])

    def test_shared_middle_word(self):
        old, _ = diff_words(
            "hiring: fill the seat fast",
            "hiring: take the time, the team lives with the choice",
        )
        self.assertEqual(old[2], (" the ", False))

    def test_space_does_not_anchor(self):
        _, new = diff_words(
            "stack: frontend or backend, pick one",
            "stack: whatever the client and the team need",
        )
        self.assertEqual(changed(new), ["whatever the client and the team need"])

    def test_operator_swap(self):
        old, new = diff_words("role: manager || engineer", "role: manager && engineer")
        self.assertEqual(changed(old), ["||"])
        self.assertEqual(changed(new), ["&&"])


if __name__ == "__main__":
    unittest.main()
