"""Word-level diff for one old/new line pair, the way GitHub highlights changed words."""
import difflib
import re

Segment = tuple[str, bool]

# Words keep apostrophes, dots and plus signs ("I'll", "Node.js", "C++");
# hyphens and other punctuation are separate tokens so "half-finished" can share "finished".
TOKEN = re.compile(r"\s+|[A-Za-z0-9'+.]+|[^\sA-Za-z0-9]")


def _is_junk(token: str) -> bool:
    # Spaces and list punctuation may not anchor a match on their own.
    return token.isspace() or token in ",;"


def _flags(tokens: list[str], ranges: list[tuple[int, int]]) -> list[bool]:
    flags = [False] * len(tokens)
    for lo, hi in ranges:
        for k in range(lo, hi):
            flags[k] = True
    # Whitespace between two changed tokens joins them into one highlighted run.
    for k, token in enumerate(tokens):
        if token.isspace() and 0 < k < len(tokens) - 1 and flags[k - 1] and flags[k + 1]:
            flags[k] = True
    # A run never starts or ends with whitespace.
    for k, token in enumerate(tokens):
        if token.isspace() and flags[k]:
            before = k > 0 and flags[k - 1]
            after = k < len(tokens) - 1 and flags[k + 1]
            if not (before and after):
                flags[k] = False
    return flags


def _segments(tokens: list[str], flags: list[bool]) -> list[Segment]:
    segs: list[Segment] = []
    for token, flag in zip(tokens, flags):
        if segs and segs[-1][1] == flag:
            segs[-1] = (segs[-1][0] + token, flag)
        else:
            segs.append((token, flag))
    return segs


def diff_words(old: str, new: str) -> tuple[list[Segment], list[Segment]]:
    """Return (old_segments, new_segments); each segment is (text, changed)."""
    a, b = TOKEN.findall(old), TOKEN.findall(new)
    ops = difflib.SequenceMatcher(_is_junk, a, b, autojunk=False).get_opcodes()
    a_ranges = [(i1, i2) for tag, i1, i2, _, _ in ops if tag != "equal"]
    b_ranges = [(j1, j2) for tag, _, _, j1, j2 in ops if tag != "equal"]
    return _segments(a, _flags(a, a_ranges)), _segments(b, _flags(b, b_ranges))
