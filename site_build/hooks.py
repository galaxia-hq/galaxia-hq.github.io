"""The blog, as MkDocs hooks: which pages are posts, their list on the home page, each post's
neighbours, and the Atom feed.

A post is content/posts/<slug>/index.md, its figures beside it. Its front matter must have `title`,
`date` (YYYY-MM-DD) and `summary` (a sentence or two, shown on the home page and in the feed), and may
have `authors` and `logos` (keys of `extra.authors` and `extra.logos` in mkdocs.yml), `original_url`
(where the post first appeared) and `draft: true`. A draft shows in `mkdocs serve`, marked as one,
and is left out of `mkdocs build`, which is what the workflow deploys.
"""

from __future__ import annotations

import datetime
import html
import math
import re
from pathlib import Path

from mkdocs.exceptions import PluginError
from mkdocs.utils import meta as front_matter

POST_PATH = re.compile(r"posts/([^/]+)/index\.md")
WORDS_PER_MINUTE = 230

serving = False
posts: list[dict] = []  # newest first


def on_startup(command, dirty):
    global serving
    serving = command == "serve"


def on_files(files, config):
    """Reads every post's front matter, checks it, and drops drafts (with their figures) from a build."""
    found = []
    for file in list(files):
        match = POST_PATH.fullmatch(file.src_uri)
        if not match:
            continue
        slug = match.group(1)
        body, meta = front_matter.get_data(Path(file.abs_src_path).read_text(encoding="utf-8"))
        if meta.get("draft") and not serving:
            for other in list(files):
                if other.src_uri.startswith(f"posts/{slug}/"):
                    files.remove(other)
            continue
        found.append(_post(file, slug, body, meta, config))
    found.sort(key=lambda post: (post["date"], post["title"]), reverse=True)
    posts[:] = found
    return files


def _post(file, slug, body, meta, config):
    where = file.src_uri
    missing = [key for key in ("title", "date", "summary") if not meta.get(key)]
    if missing:
        raise PluginError(f"{where}: its front matter has no {', '.join(missing)}")
    date = meta["date"]
    if isinstance(date, datetime.datetime):
        date = date.date()
    elif isinstance(date, str):
        try:
            date = datetime.date.fromisoformat(date)
        except ValueError:
            raise PluginError(f"{where}: date {date!r} is not YYYY-MM-DD") from None
    known_authors, known_logos = config.extra.get("authors", {}), config.extra.get("logos", {})
    for field, known in (("authors", known_authors), ("logos", known_logos)):
        unknown = [key for key in meta.get(field, []) if key not in known]
        if unknown:
            raise PluginError(f"{where}: {field} {', '.join(unknown)} not in mkdocs.yml's extra.{field}")
    words = len(re.sub(r"<[^>]+>", " ", body).split())
    return {
        "slug": slug,
        "url": file.url,  # from the site's root: posts/<slug>/
        "title": meta["title"],
        "summary": meta["summary"],
        "date": date,
        "date_text": f"{date:%B} {date.day}, {date.year}",
        "minutes": max(1, math.ceil(words / WORDS_PER_MINUTE)),
        "authors": [known_authors[key] for key in meta.get("authors", [])],
        "logos": [known_logos[key] for key in meta.get("logos", [])],
        "original_url": meta.get("original_url"),
        "draft": bool(meta.get("draft")),
    }


def on_page_markdown(markdown, page, config, files):
    if POST_PATH.fullmatch(page.file.src_uri):
        page.meta.setdefault("template", "post.html")
    elif page.file.src_uri.startswith("docs/"):
        page.meta.setdefault("template", "docs.html")
    return markdown


def on_page_context(context, page, config, nav):
    context["posts"] = posts
    for index, post in enumerate(posts):
        if post["url"] == page.url:
            context["post"] = post
            context["newer"] = posts[index - 1] if index > 0 else None
            context["older"] = posts[index + 1] if index + 1 < len(posts) else None
    docs = next((item for item in nav.items if item.is_section and item.title == "Docs"), None)
    context["docs"] = docs
    if docs and page.file.src_uri.startswith("docs/"):
        pages = list(_pages(docs))
        index = next((i for i, other in enumerate(pages) if other.url == page.url), None)
        if index is not None:
            context["docs_previous"] = pages[index - 1] if index > 0 else None
            context["docs_next"] = pages[index + 1] if index + 1 < len(pages) else None
    return context


def _pages(section):
    """The docs' pages in the order of their navigation, through its groups."""
    for item in section.children:
        if item.is_section:
            yield from _pages(item)
        elif item.is_page:
            yield item


def on_post_build(config):
    """feed.xml: an Atom feed of the published posts, newest first."""
    site = config.site_url.rstrip("/") + "/"
    published = [post for post in posts if not post["draft"]]
    updated = published[0]["date"] if published else datetime.date.today()

    def stamp(day):
        return f"{day.isoformat()}T00:00:00Z"

    entries = []
    for post in published:
        authors = "".join(
            f"<author><name>{html.escape(author['name'])}</name></author>" for author in post["authors"]
        )
        entries.append(
            f"<entry><title>{html.escape(post['title'])}</title>"
            f'<link href="{site}{post["url"]}"/><id>{site}{post["url"]}</id>'
            f"<published>{stamp(post['date'])}</published><updated>{stamp(post['date'])}</updated>"
            f"{authors}<summary>{html.escape(post['summary'])}</summary></entry>"
        )
    feed = (
        '<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">'
        f"<title>{html.escape(config.site_name)}</title>"
        f'<link href="{site}"/><link rel="self" href="{site}feed.xml"/><id>{site}</id>'
        f"<updated>{stamp(updated)}</updated>{''.join(entries)}</feed>\n"
    )
    Path(config.site_dir, "feed.xml").write_text(feed, encoding="utf-8")
