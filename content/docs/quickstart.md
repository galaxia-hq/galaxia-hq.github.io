---
title: Quick start
---

This page takes you from nothing to an agent working in Galaxia: install it, start it, and give an agent its first
task.

## What you need

- macOS or Linux.
- Python 3.11 or newer.
- Node.js 22.13 or newer. Galaxia builds its page with it, using pnpm through Corepack, which comes with Node.
- Git.
- At least one coding agent, installed and signed in: Claude Code, Codex, Antigravity, OpenCode or Pi. Galaxia
  runs the ones it finds on your machine.

## Install

```sh
git clone https://github.com/galaxia-hq/Galaxia.git
cd Galaxia
python3 -m venv .venv
.venv/bin/pip install -e .
node build.mjs
```

`pip install` installs Galaxia, together with ag, the context manager it is built on, and its support for each
coding agent. `node build.mjs` builds the page; if you skip it, Galaxia builds the page the first time it starts.

The commands below assume `galaxia` is on your `PATH`. Run `source .venv/bin/activate` first, or call
`.venv/bin/galaxia` instead.

## Start Galaxia

```sh
galaxia start
```

Galaxia starts in the background and opens [http://127.0.0.1:4200](http://127.0.0.1:4200) in your browser. The
command returns as soon as the page answers.

| Option | What it does |
|---|---|
| `--port N` | Serve the page on port `N` instead of 4200. |
| `--no-open` | Don't open the browser. |

Galaxia keeps everything in its home folder, `~/.galaxia`. To use another one, set `GALAXIA_HOME`, or pass
`--home DIR` before the command (`galaxia --home DIR start`).

The first start also installs Galaxia's apps in the background, each from its own repository: Files, Notes,
Browser, LaTeX Editor, DocWriter, Paper news, Slack and Terminal.

## Start your first agent

Each agent Galaxia runs is called an *actor*. A new tab shows a box that says **Message a new actor**, and under it
three choices:

| Choice | What it sets |
|---|---|
| **In** | The group the actor joins. Actors in the same group share context, so each one knows what the others have done. It can also run on its own. |
| **Directory** | The folder the actor works in. |
| **On** | The coding agent that runs it, such as Claude Code or Codex. |

Type what you want done and press Enter (Shift+Enter starts a new line). The actor appears in the list on the
left, and you can follow it and keep talking to it from there. If the list has no group yet, make one with the
folder button at the top of the list first.

You can also start an actor from a terminal. It works in the folder you run the command in, and your terminal is
attached to it:

```sh
galaxia claude "Add a README to this project"
```

Use `galaxia codex`, `galaxia antigravity`, `galaxia opencode` or `galaxia pi` for the other coding agents, and
`--group NAME` to choose its group. What you type goes to the actor, and what it prints shows in your terminal.
Closing the terminal only detaches it: the actor keeps working, and it is in the list like any other.

## Stop and update

| Command | What it does |
|---|---|
| `galaxia status` | Shows what is running. |
| `galaxia stop` | Stops the page's server. Your actors keep running. |
| `galaxia stop --all` | Stops everything, actors included. |
| `galaxia update` | Updates Galaxia to its repository's newer commits. It first says what will change, and what restarting will close, then runs the tests the change can affect, then updates. |

Run `galaxia --help` for every command.

## Next steps

- **Settings** opens from the menu of the Galaxia logo at the top left. There you choose the coding agent new
  actors run on, the page's look, and which apps are installed.
- **Building on Galaxia:** start with [Writing an app](developers/writing-an-app.md) or
  [Harnesses](developers/harnesses.md), under *For developers*.
