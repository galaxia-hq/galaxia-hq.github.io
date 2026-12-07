---
title: Quick start
---

## Install

<p class="reqs">Requires macOS or Linux, Python 3.11+, Node.js 22.13+ (the platform runs on it), git, and a coding
agent you are signed in to: Claude Code, Codex, Antigravity (with <code>GEMINI_API_KEY</code> set), OpenCode or Pi.</p>

```sh
git clone https://github.com/galaxia-hq/Galaxia.git
cd Galaxia
python3 -m venv .venv
.venv/bin/pip install -e .
node build.mjs
```

`node build.mjs` builds Galaxia's page. If you skip it, Galaxia builds the page the first time it starts.

The commands below assume `galaxia` is on your `PATH`: run `source .venv/bin/activate` first, or use
`.venv/bin/galaxia`.

## Set the Gatherer's model

Galaxia manages context with [Actor-Gatherer](../posts/actor-gatherer/index.md), whose Gatherer needs a model. Until
you set one, context management doesn't work. The simplest choice is a coding agent on your own Claude or ChatGPT
login:

```sh
galaxia config model claude-code/sonnet     # runs Claude Code for the Gatherer
galaxia config model codex/gpt-6-sol        # runs Codex; needs: pip install -e ".[codex]"
```

Or use any model [LiteLLM](https://docs.litellm.ai/docs/providers) supports, named as `provider/model`, with that
provider's API key set:

```sh
galaxia config model gemini/gemini-3.8-flash    # the key from GEMINI_API_KEY
export GEMINI_API_KEY=...
```

`galaxia config model` alone shows the current model. Once Galaxia is running, you can also set it in Settings,
under **Gatherer model**.

## Start Galaxia

```sh
galaxia start              # in your browser
galaxia start desktop      # or in the desktop app
```

Galaxia starts in the background and opens [http://127.0.0.1:4200](http://127.0.0.1:4200) in your browser, or in
the [desktop app](#the-desktop-app).

| Option | What it does |
|---|---|
| `--port N` | Serve the page on port `N` instead of 4200. |
| `--no-open` | Start Galaxia without opening it anywhere. |

Galaxia keeps everything in its home folder, `~/.galaxia`. To use another one, set `GALAXIA_HOME`, or pass
`--home DIR` before the command (`galaxia --home DIR start`).

The first start also installs Galaxia's [apps](#the-apps) in the background.

## Start your first agent

Each agent Galaxia runs is called an *actor*. A new tab shows a box that says **Message a new actor**, with three
choices under it:

| Choice | What it sets |
|---|---|
| **In** | The group the actor joins. Actors in the same group share context, so each one knows what the others have done. An actor can also run on its own. |
| **Directory** | The folder the actor works in. |
| **On** | The coding agent that runs it, such as Claude Code or Codex. |

Type what you want done and press Enter (Shift+Enter starts a new line). The actor appears in the list on the
left, and you follow it and keep talking to it in its Chat. If the list has no group yet, make one first with the
folder button at the top of the list.

<figure class="wide"><picture><source media="(prefers-color-scheme: dark)" srcset="../figures/new-actor-dark.png"><img src="../figures/new-actor.png" alt="A new tab: the box Message a new actor, holding a request to plan a release on a Notes page and do its first to-do, with In catalogue, Directory /tmp/catalogue and On Claude Code under it; below, buttons to open Browser, DocWriter, Files, LaTeX Editor, Notes, Paper news, Slack and Terminal."></picture><figcaption>A new tab. The buttons under the box open an app on its own.</figcaption></figure>

You can also start an actor from a terminal. It works in the current folder, and your terminal is attached to it:

```sh
galaxia claude "Add a README to this project"
```

Use `galaxia codex`, `galaxia antigravity`, `galaxia opencode` or `galaxia pi` for the other coding agents. To
choose the group, put `--group NAME` before the agent's name (`galaxia --group backend codex`). Closing the terminal
doesn't stop the actor: it keeps working, and it's in the list like any other.

## Work across apps

Apps open beside an actor's Chat, in the same tab: ⌘-click an app in the list, or click a link the actor gives you.
Actors use the same apps you do. Below, the actor from the new tab above was asked to plan a release in Notes, make
the first change, and show it in Files. It made the Notes page, ticked the to-do it finished, and opened
`catalogue.py` in Files at the line where its new function starts. Files marks the lines it changed with its avatar,
and the links in its replies open the page and the file.

<figure class="wide full"><a href="../figures/work-across-apps.png"><picture><source media="(prefers-color-scheme: dark)" srcset="../figures/work-across-apps-dark.png"><img src="../figures/work-across-apps.png" alt="Galaxia with one task open: on the left, the list with the group catalogue, its actor and the apps Notes and Files; top middle, Notes showing the page Release 0.2 with three to-dos, the first ticked; top right, Files showing catalogue.py at line 33, where the actor's new function by_author starts, its changes marked with its avatar; below, the actor's Chat: the request and its reply linking to the Notes page and catalogue.py, then a request to show by_author in Files and its answer."></picture></a><figcaption>One task: the actor's Chat, with the Notes page it made and Files showing its change.</figcaption></figure>

It works the other way too: you can point an actor at something in an app without copying it into a message, such
as a line in Notes, text selected in Files, or an element of a page in the Browser. And because actors in the same
group share context, another actor asked to "do the next to-do" knows about the page and what the first one changed.

### The apps

Galaxia's apps are familiar ones, a notebook, a file editor, a browser and Slack among them, made to work with
agents. Each is its own repository, with a README.

| App | What it is | With agents |
|---|---|---|
| [Files](https://github.com/galaxia-hq/galaxia-files) | A folder's files, to read and edit: text, images, PDFs, sound and video. | Marks which actor changed which files and lines, with its avatar. Select text and **Send to an actor**; an actor opens a file at a line for you. |
| [Notes](https://github.com/galaxia-hq/galaxia-notes) | Pages of to-dos, lists, tables and pictures: a notebook for each group. | Send a line, or several, to an actor (or type @), and follow it on the Work page. Actors read and change pages, and link to them in their replies. |
| [Browser](https://github.com/galaxia-hq/galaxia-browser) | A Chrome tab you and an agent share. | You see each of the agent's actions on the page as it makes it, and it's told what you do there. **Pick** an element or an area of the page to show it to the agent. |
| [LaTeX Editor](https://github.com/galaxia-hq/galaxia-latex) | A paper's LaTeX, built as you edit, with its PDF beside it and SyncTeX between them. | It has an agent of its own, and your actors can edit the same files with you at once. Select text and send it to an actor. |
| [DocWriter](https://github.com/galaxia-hq/galaxia-docwriter) | A draft you write with an agent. Built on [DocWriter](https://github.com/docwriter-org/docwriter) (MIT). | The agent's edits are proposed beside your text until you accept them, and you discuss them with it in comment threads. |
| [Paper news](https://github.com/galaxia-hq/galaxia-paper-news) | Each weekday's new arXiv papers in your categories. | Its agent picks the papers related to your research and tells you about them. |
| [Slack](https://github.com/galaxia-hq/galaxia-slack) | Your Slack conversations, as messages arrive. | **Reply with agent** or **Draft with agent** on a message. Agents are told of new messages while they work with it, and only you send what they draft. |
| [Terminal](https://github.com/galaxia-hq/galaxia-terminal) | Your own shell in a folder, beside your actors. | None: it's yours alone, and gives agents no tools. |

Install, update or remove apps from **Settings**, under **Apps**. You can also write apps of your own, and install
them the same way; see [Writing an app](developers/writing-an-app.md).

## The desktop app

Galaxia also runs as a desktop app, in its own window. There the Browser app shows web pages directly instead of
streaming them from a hidden Chrome, and you can drag a tab out into a new window. Start it with:

```sh
galaxia start desktop
```

The first time, this downloads Electron (about 120 MB) and builds the app. After that it opens in a few seconds. It's
rebuilt each time, so it stays current after a `git pull`, and if it's already open, its window comes to the front.
On a Mac it appears in the Dock as **Galaxia**, and you can open it from there too. If Galaxia isn't running when you
do, the app starts it, which needs `galaxia` on your login shell's `PATH`.

## Stop and update

| Command | What it does |
|---|---|
| `galaxia status` | Shows what is running. |
| `galaxia stop` | Stops the page's server. Your actors keep running. |
| `galaxia stop --all` | Stops everything, actors included. |
| `galaxia update` | Updates Galaxia. It first tells you what will change and what will restart. |

For every command, run `galaxia --help` or see [The `galaxia` command](cli.md).

## Next steps

- **Settings** opens from the Galaxia logo's menu at the top left. There you choose the coding agent new actors run
  on, the page's look, and which apps are installed.
- **Building on Galaxia:** start with [Writing an app](developers/writing-an-app.md) or
  [Harnesses](developers/harnesses.md).
