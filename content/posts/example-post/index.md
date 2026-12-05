---
title: How to write a post
date: 2026-12-05
summary: "A template that shows what a post can hold: sections, code, tables, figures and notes. It is a draft, so only the local preview shows it."
authors: [sepanta]
draft: true
---

Copy this folder to start a post: `content/posts/<slug>/index.md` is the post, and its figures go beside it.
The folder's name is the post's address, `galaxia-hq.github.io/posts/<slug>/`.

## Front matter

Every post starts with its front matter, between two `---` lines:

```yaml
---
title: How to write a post          # required
date: 2026-12-05                    # required, YYYY-MM-DD; posts are listed newest first
summary: "One or two sentences."    # required, shown on the home page and in the feed
authors: [sepanta, kerem]           # keys of extra.authors in mkdocs.yml
logos: [berkeley, epic]             # optional, keys of extra.logos
original_url: https://...           # optional, where the post first appeared
draft: true                         # optional; a draft is left out of the published site
---
```

## Sections

Each `##` heading is a section in the side navigation, and each `###` under it a subsection, which
folds under its section until the reader gets there.

### A subsection

Headings below `###` stay out of the navigation.

## Code

```python
def gather(events, task):
    """What the Actor sees: the events that matter to its task."""
    return [event for event in events if event.relevant_to(task)]
```

## Tables

| Harness     | Integration      |
|-------------|------------------|
| Claude Code | hooks            |
| Codex       | its own protocol |

## Figures

A figure beside the post is linked by its name, `![What it shows](figure.png)`. For a caption, write the
figure as HTML:

<figure class="wide full"><img src="../actor-gatherer/figures/architecture.png" alt="The Actor-Gatherer architecture"><figcaption>Fig. 1. A caption under the figure.</figcaption></figure>

Two figures side by side go in `<div class="figs">`, three in `<div class="figs figs3">`.

## Notes

<div class="note" markdown>
A note is set off from the text. Markdown works inside it, as in **this** and `this`.
</div>

Footnotes work too.[^1]

[^1]: They are listed at the end of the post.
