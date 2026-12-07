---
title: The galaxia command
---

Here is a reference sheet for Galaxia commands. 
`galaxia` starts and stops Galaxia, changes its settings, starts actors in your terminal, and lets an actor reach
the others from its shell. Every command works on one **home**, the folder where Galaxia keeps everything:
`~/.galaxia` by default, or the folder in `GALAXIA_HOME`, or one given with `--home DIR` before the command
(`galaxia --home DIR start`).

## Commands

### The platform

| Command | What it does |
|---|---|
| `galaxia start [browser \| desktop]` | Starts Galaxia in the background and opens its page, http://127.0.0.1:4200, in your browser (the default) or in the [desktop app](quickstart.md#the-desktop-app). `--port N` uses another port, and `--no-open` opens nothing. |
| `galaxia status` | Shows what is running. |
| `galaxia stop` | Stops the page's server. Your actors keep running. |
| `galaxia stop --all` | Stops everything, actors included. |
| `galaxia restart` | Restarts the parts you name (`--log`, `--machines`, `--agents`, `--context`, `--hooks` or `--web`) and leaves the rest running. With none named, it restarts the page's server. |
| `galaxia update` | Updates Galaxia, as **Update** in Settings does. It first tells you what will change and what will restart, and runs the tests the change can affect. `--plan` only shows what it would do. |
| `galaxia home` | Prints the home folder. |

### Actors

| Command | What it does |
|---|---|
| `galaxia claude [what to ask]` | Starts a Claude Code actor in the current folder, attached to your terminal. Closing the terminal detaches it, and the actor keeps working. `codex`, `antigravity`, `opencode` and `pi` start the other harnesses. |
| `galaxia attach <actor>` | Attaches your terminal to a running actor. Ctrl-\ detaches. |
| `galaxia actors ...` | Lists the other actors of the group, messages one, starts a new one, or messages the coordinator agent. Works from an actor's shell or yours. See [Actors and coordinator agents](#actors-and-coordinator-agents). |
| `galaxia groups ...` | Lists the groups and changes them: moving an actor or a folder, merging and renaming groups. |
| `galaxia tasks [path]` | Lists the folders, tasks, actors and apps, browsed like a directory. |

### Apps

| Command | What it does |
|---|---|
| `galaxia apps list` | Lists the group's apps and their tools. |
| `galaxia apps install <source>` | Installs an app from a folder or a git URL, or one that comes with Galaxia, by name. |
| `galaxia apps update <name>` | Updates an app installed from git to its newest commit. |
| `galaxia apps uninstall <name>` | Uninstalls an app: its windows close, and agents lose its tools. |
| `galaxia apps help <name>` | Shows an app's instructions and tools. |
| `galaxia apps call ...` | Calls one of an app's tools, as an actor does. |

### Settings

| Command | What it does |
|---|---|
| `galaxia config` | Shows where the settings file is, and the command each harness runs. |
| `galaxia config model [NAME]` | Shows or sets the Gatherer's model, with `--api-base URL` and `--key-env VAR` for LiteLLM (see [`[context.model]`](#contextmodel)). |
| `galaxia config list` | Lists the context policies and context sources, and any problem with them. |
| `galaxia config groups` | Lists the groups, with each one's policy, context sources and last activity. |
| `galaxia config show <group>` | Shows a group's settings. |
| `galaxia config new <group>` | Creates a group before any actor joins it, with `--policy P`, `--poller X` (a context source, repeatable) or `--no-pollers`. |

### Other machines

| Command | What it does |
|---|---|
| `galaxia machines [list]` | Lists the other machines this home runs commands on. |
| `galaxia machines add NAME REACH...` | Adds one. `REACH` is the command that runs Python 3 there, such as `ssh vm python3`. `--home DIR` sets the home there. |
| `galaxia machines remove NAME` | Removes one. |

## Options

These go before the harness's name: `galaxia --group docs claude`.

| Option | What it does |
|---|---|
| `--group NAME` | Starts the actor in that group, creating it if needed. Without it, the actor joins the group set in `[start] group`, `default` at first. |
| `--group .` | Starts the actor in a new group of its own, sharing context with no one. |
| `--policy P` | Makes the new group with the context policy `P`. Refused if the group exists with another policy. |
| `--poller X` | Makes the new group with the context source `X` (repeatable). |
| `--no-pollers` | Makes the new group with no context sources. |
| `--channel ID` | Uses `ID` as the session's id. Useful for Codex and Antigravity, which otherwise get an id only at their first model call. |
| `--dry-run` | Prints the command and environment that would run, and runs nothing. |
| `--quiet` | Starts the harness without Galaxia's notes on what it set up. Problems still print. |

## Actors and coordinator agents

Every actor is told about the others in its group and about `galaxia actors`, which it can run in its shell:

```sh
galaxia actors                         # the other actors of this group
galaxia actors show 1a2b3c4d           # what one was asked, said last, changed
galaxia actors who src/app.py          # which actors changed a file lately
galaxia actors send 1a2b3c4d "..."     # a message, typed into its conversation
galaxia actors new --subagent "..."    # a new actor for part of its task
galaxia actors wait 1a2b3c4d           # until it is done; its final reply
galaxia actors send coordinator "..."  # to the coordinator agent over it
```

A **coordinator agent** coordinates the actors in a folder of the list, in a group, or in every group. Start one
from a group's or folder's **+** menu in the list, and talk to it like any actor: "after actor A is done, tell actor
B to do X", or "when A is done, start another actor on what it left". When an actor finds another one working on its
files or its task, it stops and tells the coordinator agent, which decides who does what.

## The home folder

```text
~/.galaxia/
  config.toml           the settings (see Settings below)
  groups/<group>.toml   each group's policy and context sources
  plugins/              your own policies and harnesses
  log.db                the log: every event of every group
  agents/               the agent layer's databases and the actors' logs
  apps/                 the apps installed, each with its data
  galaxia.db            the platform's records of groups and actors
  app_settings.json     what you chose for each app on the Apps page
  machines.json         the other machines the home runs commands on
  run/                  what a running home has: sockets, process ids
  logs/                 the processes' logs
```

## Settings

Every setting is in the home's `config.toml`, written the first time you run `galaxia`, with every default and a
comment on each. The Settings page edits the same file. Its tables:

```toml
[context]                    # the policy a new group gets
[context.model]              # the Gatherer's model
[context.policies.<name>]    # your own policies, or variants of the built-in one

[groups]                     # a new group's context sources

[start]                      # the group actors join, the detach key, the default harness
[harnesses.<name>]           # how Galaxia starts each harness
```

### `[context]`

`policy` is the context policy a new group gets, `proactive_context_manager` at first. A group keeps its policy once
used. To try another, start a new group with `--policy`.

### `[context.model]`

The Gatherer's model. It has no default: set it with `galaxia config model NAME`, or in Settings under **Gatherer
model**.

| Key | What it is |
|---|---|
| `model` | `claude-code/<model>` or `codex/<model>` for a coding agent running on your own login (Codex needs `pip install -e ".[codex]"`), or any other `provider/model` through [LiteLLM](https://docs.litellm.ai/docs/providers), such as `gemini/gemini-3.8-flash`. `GALAXIA_LLM_MODEL` overrides it. |
| `api_base` | For LiteLLM: a LiteLLM proxy, or any OpenAI-compatible endpoint. `GALAXIA_LLM_URL` overrides it. |
| `key_env` | For LiteLLM: the environment variable holding the key. Without it, the key is the provider's own variable, such as `GEMINI_API_KEY`. `GALAXIA_LLM_KEY` overrides it. |

### `[context.policies.<name>]`

A policy a group can use besides the built-in one. It can be the built-in policy with other options:

```toml
[context.policies.pcm_small]
class = "galaxia.agents.context.policies.proactive_context_manager:ProactiveContextManager"
[context.policies.pcm_small.options]
max_context_tokens = 100000
```

or a policy of your own, a `Policy` subclass in a file in `plugins/`:

```toml
[context.policies.mine]
file = "mine.py"
class = "MyPolicy"
options = {}
```

### `[groups]`

`context_sources` lists the context sources a new group starts with, `["file_activity"]` at first, which records
the files an actor's commands change. To change an existing group's, edit its `groups/<group>.toml`.

### `[start]`

| Key | What it is |
|---|---|
| `group` | The group `galaxia <harness>` starts an actor in, `default` at first. `"."` gives each actor a group of its own. |
| `detach_key` | The key that detaches your terminal from an actor: `"ctrl-\\"` (the default), or `"none"`, where every key goes to the actor and closing the terminal detaches. |
| `harness` | The harness a new actor runs on when none is named, as with the page's **+ Agent**. |

### `[harnesses.<name>]`

Each harness's settings, over its defaults. Every harness has `command`, the command that runs it, and `env`, extra
environment for it alone. Claude Code, Codex and Antigravity also have `port`, the first port their hook server
tries. To add a harness of your own, name its class, `class = "file.py:Class"`, a `Harness` subclass in a file in the
home. See [Harnesses](developers/harnesses.md).
