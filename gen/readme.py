"""Compose README.md: PR image, the comment as real HTML (clickable links), the merge box, LinkedIn."""
from html import escape


def _picture(name: str, alt: str, width: int) -> str:
    return (
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">\n'
        f'  <img src="assets/{name}-light.svg" width="{width}" alt="{escape(alt, quote=True)}">\n'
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
        f'<td valign="top"><img src="{escape(comment["avatar"], quote=True)}" width="40" height="40" alt="{author}"></td>\n'
        f"<td>\n<b>{author}</b> commented\n<ul>\n" + "\n".join(items) + "\n</ul>\n</td>\n"
        "</tr>\n</table>"
    )


def render_readme(content: dict) -> str:
    pr, merge = content["pr"], content["merge"]
    pr_alt = f"{pr['title']}: {pr['hunk']}. " + "; ".join(line["new"] for line in pr["lines"])
    parts = [
        _picture("pr", pr_alt, 1040),
        _comment(content["comment"]),
        f'<a href="{escape(merge["mailto"], quote=True)}">\n'
        + _picture("merge", f"{merge['button']}: email me", 1040)
        + "\n</a>",
        f"<p>{escape(merge['linkedin_before'])}{_a(merge['linkedin'], merge['linkedin_text'])}"
        f"{escape(merge['linkedin_after'])}</p>",
    ]
    return "\n\n".join(parts) + "\n"
