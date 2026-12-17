"""Compose README.md: PR image, the comment as real HTML (clickable links), the merge box, LinkedIn."""
from html import escape

from gen.merge_svg import SPLIT
from gen.pr_svg import WIDTH


def _picture(name: str, alt: str, width, sep: str = "\n") -> str:
    """<picture> with the light SVG as the default and the dark one for dark-theme visitors.

    sep="" keeps it on one line, so pictures placed next to each other leave no gap.
    """
    indent = "  " if sep else ""
    return (
        f"<picture>{sep}"
        f'{indent}<source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">{sep}'
        f'{indent}<img src="assets/{name}-light.svg" width="{width}" alt="{escape(alt, quote=True)}">{sep}'
        "</picture>"
    )


def _a(url: str, text: str) -> str:
    return f'<a href="{escape(url, quote=True)}">{escape(text)}</a>'


def _comment(comment: dict) -> str:
    items = []
    for p in comment["projects"]:
        links = " · ".join(_a(link["url"], link["label"]) for link in p["links"])
        items.append(
            f"<li><b>{_a(p['url'], p['name'])}</b>: {escape(p['blurb'])}<br>\n"
            f"{p['medal']} {escape(p['placing'])} · {links}</li>"
        )
    author = escape(comment["author"])
    return (
        "<table>\n<tr>\n"
        f'<td valign="top"><a href="https://github.com/{author}"><img src="{escape(comment["avatar"], quote=True)}" '
        f'width="40" height="40" alt="{author}"></a></td>\n'
        f"<td>\n<b>{author}</b> commented <kbd>Author</kbd>\n<ul>\n" + "\n".join(items) + "\n</ul>\n</td>\n"
        "</tr>\n</table>"
    )


def render_readme(content: dict) -> str:
    pr, merge = content["pr"], content["merge"]
    pr_alt = f"{pr['title']}: {pr['hunk']}. " + "; ".join(line["new"] for line in pr["lines"])
    left_pct = f"{100 * SPLIT / WIDTH:.2f}%"
    right_pct = f"{100 - 100 * SPLIT / WIDTH:.2f}%"
    linkedin_line = merge["linkedin_before"] + merge["linkedin_text"] + merge["linkedin_after"]
    # One line, no whitespace between the two links: the halves must touch.
    merge_row = (
        f'<a href="{escape(merge["mailto"], quote=True)}">'
        + _picture("merge-left", f"{merge['button']}: email me", left_pct, sep="")
        + f'</a><a href="{escape(merge["linkedin"], quote=True)}">'
        + _picture("merge-right", linkedin_line, right_pct, sep="")
        + "</a>"
    )
    parts = [
        _picture("pr", pr_alt, WIDTH),
        _comment(content["comment"]),
        f"<p>{merge_row}</p>",
    ]
    return "\n\n".join(parts) + "\n"
