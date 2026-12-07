---
title: The galaxia command
---

`galaxia` is Galaxia's one command. It starts and stops the platform, changes its settings, starts actors attached
to your terminal, and lets an actor reach the others from its shell. Every command works on one **home**, the folder
where Galaxia keeps everything: `~/.galaxia`, or the folder `GALAXIA_HOME` names, or the one `--home DIR` names,
given first (`galaxia --home DIR start`).

## Commands

### The platform

| Command | What it does |
|---|---|
| `galaxia start [browser \| desktop]` | Starts the platform in the background, returning once its page answers, and opens the page, http://127.0.0.1:4200, in your browser (`browser`, the default) or in the [desktop app](quickstart.md#the-desktop-app) (`desktop`: the first time, this downloads Electron and builds the app). `--port N` serves it on another port, and `--no-open` opens it nowhere. |
| `galaxia status` | Shows what is running. |
| `galaxia stop` | Stops the page's server. Your actors keep running. |
| `galaxia stop --all` | Stops everything, actors included. |
| `galaxia restart` | Starts the parts named again on the code now on disk, and leaves the rest running: `--log`, `--machines`, `--agents`, `--context`, `--hooks` or `--web`. With none named, it restarts the page's server. |
| `galaxia update` | Updates Galaxia to its repository's newer commits. It first says what will change, what restarts and what that closes, then runs the tests the change can affect, then updates. `--plan` only says what it would do. Settings' **Update** does the same. |
| `galaxia home` | Prints the home's folder. |

### Actors

| Command | What it does |
|---|---|
| `galaxia claude [what to ask]` | Starts a Claude Code actor in the current folder and attaches your terminal to it: what you type goes to the actor, and what it prints shows in your terminal. Closing the terminal detaches it, and the actor keeps working. `codex`, `antigravity`, `opencode` and `pi` start the other harnesses. |
| `galaxia attach <actor>` | Attaches your terminal to an actor that is running. Ctrl-\ detaches. |
| `galaxia actors ...` | From an actor's shell, or yours: the other actors of the group, a message to one, a new actor, and the coordinator agents over it. See [Actors and coordinator agents](#actors-and-coordinator-agents). |
| `galaxia groups ...` | The home's groups, who shares context with whom, and changes to them: moving an actor or a folder, merging and renaming groups. |
| `galaxia tasks [path]` | The platform's folders, tasks, actors and apps, walked like a directory. |

### Apps

| Command | What it does |
|---|---|
| `galaxia apps list` | The group's apps and their tools. |
| `galaxia apps install <source>` | Installs an app from a folder, from a git URL, or one that comes with Galaxia by its name. |
| `galaxia apps update <name>` | Updates an app installed from git to its newest commit. |
| `galaxia apps uninstall <name>` | Uninstalls an app: its windows close, and agents lose its tools. |
| `galaxia apps help <name>` | An app's instructions and its tools. |
| `galaxia apps call ...` | Calls one of an app's tools, as an actor does. |

### Settings

| Command | What it does |
|---|---|
| `galaxia config` | Shows where the settings are, and what each harness resolves to. |
| `galaxia config model [NAME]` | Shows or sets the Gatherer's model, with `--api-base URL` and `--key-env VAR` for LiteLLM (see [`[context.model]`](#contextmodel)). |
| `galaxia config list` | Lists every policy and context source there is, and any problem with them. |
| `galaxia config groups` | Lists every group: its policy, context sources, events and last activity. |
| `galaxia config show <group>` | Shows a group's settings. |
| `galaxia config new <group>` | Creates a group ahead of use, with `--policy P`, `--poller X` (repeatable) or `--no-pollers`. |

### Other machines

| Command | What it does |
|---|---|
| `galaxia machines [list]` | The machines other than this one that the home runs commands on. |
| `galaxia machines add NAME REACH...` | Adds one. `REACH` is the command that runs Python 3 there, such as `ssh vm python3`, and `--home DIR` names the home there. |
| `galaxia machines remove NAME` | Removes one. |

## Options

These go before the harness's name: `galaxia --group docs claude`.

| Option | What it does |
|---|---|
| `--group NAME` | Starts the actor in the group named, made if it doesn't exist. Without it, the actor joins the group `[start] group` names, `default` at first. |
| `--group .` | Starts the actor in a new group of its own, sharing context with no one. |
| `--policy P` | Makes the new group with the context policy `P`. Refused if the group exists with another policy. |
| `--poller X` | Makes the new group with the context source `X` (repeatable). |
| `--no-pollers` | Makes the new group with no context sources. |
| `--channel ID` | Gives the session the id `ID` from its start, for a harness that picks its session's id only at its first call (Codex, Antigravity). |
| `--dry-run` | Prints the command and environment that would run, and runs nothing. |
| `--quiet` | Starts the harness without Galaxia's notes on what it set up. Problems still print. |

## Actors and coordinator agents

Every actor is told about the others in its group, and about `galaxia actors`, which it runs in its shell:

```sh
galaxia actors                         # the other actors of this group
galaxia actors show 1a2b3c4d           # what one was asked, said last, changed
galaxia actors who src/app.py          # which actors changed a file lately
galaxia actors send 1a2b3c4d "..."     # a message, typed into its conversation
galaxia actors new --subagent "..."    # a new actor for part of its task
galaxia actors wait 1a2b3c4d           # until it is done; its final reply
galaxia actors send coordinator "..."  # to the coordinator agent over it
```

A **coordinator agent** coordinates the actors of a folder of the list, of a group, or of every group. Start one
from a group's or a folder's **+** menu in the list, and talk to it like any actor: "after actor A is done, tell
actor B to do X", or "when A is done, start another actor on what it left". When an actor finds another one working
on its files or on the same task, it stops and tells the coordinator agent over them both, which decides who does
what and tells each actor.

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

Every setting is in `config.toml`, in the home, written the first time you run `galaxia` with every default and a
comment on each. Settings changes the same file. It has these tables:

```toml
[context]                    # the policy a new group gets
[context.model]              # the Gatherer's model
[context.policies.<name>]    # your own policies, or variants of the built-in one

[groups]                     # a new group's context sources

[start]                      # the group actors join, the detach key, the default harness
[harnesses.<name>]           # how Galaxia starts each harness
```

### `[context]`

`policy` names the context policy a new group gets, `proactive_context_manager` at first. A group keeps its policy
once it has been used; to try another, start a new group with `--policy`.

### `[context.model]`

The model the Gatherer's policies call. It has no default, and the Gatherer's calls fail until you set it, with
`galaxia config model NAME` or in Settings under **Gatherer model**.

| Key | What it is |
|---|---|
| `model` | `claude-code/<model>` or `codex/<model>` for a coding agent running on your own login (Codex needs `pip install -e ".[codex]"`), or any other `provider/model` through [LiteLLM](https://docs.litellm.ai/docs/providers), such as `gemini/gemini-3.8-flash`. `GALAXIA_LLM_MODEL` overrides it. |
| `api_base` | For LiteLLM: a LiteLLM proxy, or any OpenAI-compatible endpoint. `GALAXIA_LLM_URL` overrides it. |
| `key_env` | For LiteLLM: the environment variable holding the key. Without it, the key is the provider's own variable, such as `GEMINI_API_KEY`. `GALAXIA_LLM_KEY` overrides it. |

### `[context.policies.<name>]`

A policy a group may use, besides the built-in one. It can be the built-in policy with other options:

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

`context_sources` lists the context sources a new group has on, `["file_activity"]` at first: the files an actor's
commands change, as they change. To change an existing group's, edit its `groups/<group>.toml`.

### `[start]`

| Key | What it is |
|---|---|
| `group` | The group `galaxia <harness>` starts an actor in, `default` at first. `"."` gives each actor a group of its own. |
| `detach_key` | The key that detaches your terminal from an actor: `"ctrl-\\"` (the default), or `"none"`, where every key goes to the actor and closing the terminal detaches. |
| `harness` | The harness a new actor runs on when its start names none, as the page's **+ Agent** does. Settings changes it. |

### `[harnesses.<name>]`

Each harness's settings, over its class's defaults. Every harness has `command`, the command that runs it, and
`env`, extra environment for that harness only. Claude Code, Codex and Antigravity also have `port`, the first port
their hook server tries. A harness of your own is a section naming its class, `class = "file.py:Class"`, a `Harness`
subclass in a file in the home; see [Harnesses](developers/harnesses.md).
