# galaxia-hq.github.io

Galaxia's website, blog and docs, at https://galaxia-hq.github.io/. MkDocs builds it from `content/` with the
theme in `site_build/theme/`; `site_build/hooks.py` makes the blog and the docs' navigation.

## Write a post

1. Make a folder `content/posts/<slug>/` with an `index.md` in it. The folder's name is the post's address,
   `/posts/<slug>/`, and the post's figures go beside it.
2. Start `index.md` with its front matter, then write the post in Markdown. HTML works too, for figures with
   captions and anything else Markdown can't do.

   ```yaml
   ---
   title: The post's title            # required
   date: 2026-12-05                   # required, YYYY-MM-DD; posts are listed newest first
   summary: "One or two sentences."   # required, shown on the home page and in the feed
   authors: [sepanta, kerem]          # keys of extra.authors in mkdocs.yml
   logos: [berkeley, epic]            # optional, keys of extra.logos
   original_url: https://...          # optional, where the post first appeared
   draft: true                        # optional; a draft is left out of the published site
   ---
   ```
3. Keep `draft: true` while you write. The preview shows a draft, marked as one, and the published site leaves
   it out. Remove the line to publish.

`##` headings are the post's sections in its side navigation, and `###` headings are their subsections.
Authors and logos are listed once, in `mkdocs.yml` under `extra`, and posts name them by key.
A figure with a caption is `<figure class="wide full"><img src="figures/x.png" alt="…"><figcaption>…</figcaption></figure>`;
two side by side go in `<div class="figs">`, three in `<div class="figs figs3">`, and `<div class="note" markdown>`
sets a note off from the text. The posts in `content/posts/` show these in use.

## Write a docs page

1. Add a Markdown file under `content/docs/` (developers' pages are in `content/docs/developers/`). Its front
   matter needs only a `title`, which the page prints as its heading, so the text starts with no `#` heading.
2. List it under `Docs` in `mkdocs.yml`'s `nav`. The order there is the order of the docs' side navigation, and
   a nested list is a group of pages under its name, such as *For developers*.

The open page's `##` headings are listed under it in the side navigation. Link to another page by its file,
`[Quick start](../quickstart.md)`; the build fails on a link to a page that doesn't exist.

## The home page

`content/index.md` is the home page. Its front matter's `title` and `tagline` make the line under the mark, its text is
the paragraph above the blog posts, and the posts list themselves. The mark is `content/assets/hero.svg`, the logo in
a field of stars; `python3 site_build/make_hero_svg.py` makes it again from `content/assets/logo.svg`.

## Preview

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/mkdocs serve        # http://127.0.0.1:8000, reloads as you edit; shows drafts
.venv/bin/mkdocs build        # the site as published, in site/; no drafts
```

## Publish

Merge into `main`. `.github/workflows/site.yml` builds the site and deploys it to GitHub Pages; on a pull
request it only builds, so a broken post (a missing title, an unknown author, a dead link) fails the check
first.

The home page also lists the posts, newest first, and `/feed.xml` is an Atom feed of them.
