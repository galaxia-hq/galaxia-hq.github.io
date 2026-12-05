# galaxia-hq.github.io

Galaxia's website and blog, at https://galaxia-hq.github.io/. MkDocs builds it from `content/` with the theme in
`site_build/theme/`; `site_build/hooks.py` makes it a blog.

## Write a post

1. Copy `content/posts/example-post/` to `content/posts/<slug>/`. The folder's name is the post's address,
   `/posts/<slug>/`.
2. Edit its `index.md`: the front matter (title, date, summary, authors) and then the post, in Markdown. HTML
   works too, for figures with captions and anything else Markdown can't do. Figures go in the post's folder.
3. Keep `draft: true` while you write. The preview shows a draft, marked as one, and the published site leaves
   it out. Remove the line to publish.

`##` headings are the post's sections in its side navigation, and `###` headings are their subsections.
Authors and logos are listed once, in `mkdocs.yml` under `extra`, and posts name them by key.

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
