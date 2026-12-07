---
title: Developing Galaxia
---

This page is for developers working on Galaxia itself. To install and use Galaxia, see the
[Quick start](../quickstart.md). To build an app for it, see [Standalone apps with Galaxia agents](standalone-apps.md).

## What Galaxia is made of

Galaxia runs coding agents (Claude Code, Codex, Antigravity, OpenCode and Pi) and the apps around them. Its context
management is done with [Actor-Gatherer](../../posts/actor-gatherer/index.md). Each harness has a class that holds
everything Galaxia knows about that coding agent and how to start it (see [Harnesses](harnesses.md)).

Galaxia has two layers:

- **The agent layer** (`galaxia/agents/`) runs agents, keeps track of what each one is doing, coordinates them and
  reads the event log. The rest of Galaxia reaches it only through AgentAPI (`galaxia/agents/protocols/agent_api.json`
  and the agent service's client). `tests/test_layers.py` checks this.
- **The application layer** (`galaxia/platform/`, `galaxia/sdk/`, `galaxia/testing/` and `frontend/`) is the platform,
  the host of its apps, and the tools agents call.

[Galaxia's own apps](galaxias-own-apps.md), such as Chat, the Sidebar and Settings, are in `apps/`. Its other apps
(Files, Notes, Browser, LaTeX Editor, DocWriter, Paper news, Slack and Terminal) are repositories of their own, listed
in Galaxia's index of apps, `galaxia/platform/index.toml`. A new home installs them from git on its first run. The
file editor that Files and the LaTeX Editor build on is a separate library.

## The repository's layout

```text
galaxia/                the Python package
  agents/               the agent layer
    execution/          what runs agents
      harnesses/        a folder and a class per harness: its facts, its adaptor and hook, its launch
      model_calls/      the path every model call takes: the relay, the hook base, the adaptor contract
      runtime/          the agents it runs: their terminals and headless processes, launching, answers, delivery
    context/            the context service, the context manager, the policies, the store, the context sources
    knowledge/          what is known of agents, all of it derived from the log
    organization/       who belongs where: groups, scopes and names
    service/            the agent service: the agent layer in a process of its own, and AgentAPI's handlers
    model/              the typed records every part imports, among them the catalog of event types
    protocols/          the contracts between the parts, such as agent_api.json and context.json
    settings/           the home's settings (config.toml and each group's file), read in one place
  core/                 what both layers share: the home's layout, the supervisor, the log service
  platform/             the platform, in TypeScript (src/), its build's outputs (dist/, static/, panel_kit/),
                        and Galaxia's index of apps (index.toml)
    protocols/          the app protocol as data, and its test vectors
  sdk/                  the Python SDK, installable alone (pip install galaxia/sdk): galaxia_app, the library a
                        Python app is written with, and galaxia_interface, the protocol's codecs and checks
  testing/              what an app's own repository tests itself with (galaxia.testing)
  cli/                  the galaxia command
  utils/                libraries that belong to no layer: files, terminal, processes, imports
apps/                   Galaxia's own apps (apps/README.md lists them)
examples/               an example standalone app, Messenger (examples/messenger/)
frontend/               the front end: one pnpm workspace, at the repository's root (pnpm-workspace.yaml)
  compositor/           the page the platform serves (React, TypeScript, Vite)
  desktop/              the desktop app: the page in a window of its own (Electron)
  packages/             the workspace's shared packages, among them:
    ui/                 Markdown, highlighting, LaTeX, the avatar stage, icons, live times
    tokens/             the theme as CSS variables, terminal colors included: one source for the page and kit.css
    protocol/           the protocol's core, which runs in Node and in a browser
    app/                the TypeScript SDK, @galaxia/app
    kit/                the panel kit (galaxia.js, kit.js, kit.css and their types), served at /_galaxia/
tests/                  the Python tests (the front end's own tests are in its packages)
  context/              the tests of the context side and the harnesses: Python, the TypeScript plugins' (ts/),
                        and the harnesses' recorded fixtures (fixtures/harnesses/)
  selection/            the test selector CI runs
build.mjs               the front end's build
```

The front end's imports between packages are linted (`eslint.config.mjs`). Other pages cover parts of this tree:
[The app protocol](app-protocol.md) for `galaxia/platform/protocols/`, [Standalone apps with Galaxia agents](standalone-apps.md) for
`galaxia/sdk/` and `frontend/packages/app/`, [The panel library](inside-galaxia.md#the-panel-library) for
`frontend/packages/kit/`, and [Testing an app](testing-an-app.md) for `galaxia/testing/`.

## Set up a checkout

You need Python 3.11 or newer, Node.js 22.13 or newer, and Git. The front end uses pnpm through Corepack, which comes
with Node. Clone the repository as the [Quick start](../quickstart.md) shows, then, from its root:

```sh
python3 -m venv .venv && .venv/bin/pip install -e .   # Galaxia
node build.mjs                                         # installs the front end's packages, then builds
```

The `dev` extra adds what the checks need: pyright for `tests/test_types.py`, and pycrdt for the live-document tests.
CI's Python job installs it:

```sh
.venv/bin/pip install -e ".[dev]"
```

### The build

`node build.mjs` installs the workspace's packages from its lockfile, then builds:

- the platform's page, from `frontend/compositor/` into `galaxia/platform/static/`;
- the panel kit, from `frontend/packages/kit/` into `galaxia/platform/panel_kit/`;
- the panels and TypeScript backends of Galaxia's own apps;
- the TypeScript platform, into `galaxia/platform/dist/platform.mjs`.

The platform also runs the build when it starts, if the page, a panel or a backend is missing or older than its
source, as on the first start or after a pull.

| Command | What it does |
|---|---|
| `node build.mjs` | Installs the workspace's packages, then builds. |
| `node build.mjs --if-needed` | Builds only what is missing or older than its source. |
| `node build.mjs --check` | Prints what is wrong with the build, in one line on stdout, or nothing. |
| `node build.mjs --ensure` | What the platform runs when it starts: prints what is wrong, then builds. Always exits 0. |
| `--quiet` | Hides the steps' output unless one fails. |

The build exits with 1 when it fails, and with 2 when there are no tools to build with (Node too old, or no pnpm).

## Run Galaxia on a scratch home

Your own home, `~/.galaxia`, holds your real agents, their groups and their log. When you work on Galaxia, run it on a
scratch home instead, named with `--home` before the command (see [The galaxia command](../cli.md)):

```sh
.venv/bin/galaxia --home /tmp/scratch-home start --port 4700
.venv/bin/galaxia --home /tmp/scratch-home stop --all
```

The home's supervisor (`galaxia/core/supervisor/`) runs the platform's processes: the agent service, which holds the
agents' terminals and starts the context server and the hook servers, and the web server, which runs on Node. When
the home's folder is deleted, the supervisor stops everything it runs.

Set `GALAXIA_STUB_HARNESS=1` to run a stub in place of every harness, so that no real agent is started or resumed. A
home with a `copy.json` file in it, which marks it as a copy of another home, always uses the stub.

### The galaxia command

[The galaxia command](../cli.md) lists every command. Two details matter while you develop: `galaxia status` exits
with 1 when no platform runs, and `galaxia start desktop` builds the desktop app before opening it.

After you change code, restart the part it runs in, with `galaxia restart` and the part's option. For example, a change
to a harness's hook takes effect after `galaxia restart --hooks`. The log service is started first wherever it isn't
running, and the parts you name restart in this order:

| Option | Restarts | Meanwhile |
|---|---|---|
| `--log` | the log service | Writes wait for it. A model call made meanwhile goes out without context management. |
| `--machines` | the machines service | The links to other machines reconnect, and what runs there keeps running. |
| `--agents` | the agent service | Its agents keep running, and it takes them back when it starts. |
| `--context` | the context service | |
| `--hooks` | the hook servers | A model call in progress through one is cut off. |
| `--web` (the default) | the web server | Agents and their terminals keep running. The page and panels reconnect. |

### What a home holds

[The home folder](../cli.md#the-home-folder) lists what a home holds. Beyond that list, `agents/` has the agent
layer's `agents.db` and `context.db` (the context side's tables), `log.db` also keeps withdrawn events, and
`run/address.json` says where the platform listens.

## Tests

Run these from the repository's root:

| Suite | Command |
|---|---|
| Python (all of `tests/`, the context side's tests included) | `cd tests && PYTHONPATH=.. ../.venv/bin/python -m unittest discover -s .` |
| The context side's tests alone (`tests/context/`) | `cd tests && PYTHONPATH=.. ../.venv/bin/python -m unittest discover -s context -t .` |
| The TypeScript plugins' tests (Node 22) | `node --test --experimental-strip-types --no-warnings tests/context/ts/*.test.ts` |
| The front end's packages: types, lint, unit tests | `corepack pnpm -r typecheck && corepack pnpm lint && corepack pnpm -r test` |
| The page's browser tests | `cd frontend/compositor && corepack pnpm e2e` |

The Python suite never runs on your own home (`tests/_suite_home`). If `GALAXIA_HOME` is unset or names a folder
outside the temporary folder, the suite points it at a new home in the temporary folder, and removes that home when it
exits. A home you made in the temporary folder yourself, with `mktemp -d`, is used as it is. The context side's tests
do the same when they run alone.

A test listed in `tests/quarantine.toml` still runs in CI, but its failure doesn't fail the run.

### Only the tests a change can affect

CI runs only the tests a change can affect, and you can do the same locally. The selector maps Galaxia's parts to
their tests (`tests/selection/parts.toml`). From the repository's root:

| Command | What it does |
|---|---|
| `python -m tests.selection plan --base REF [--head REF]` | Lists what the change `REF...head` selects, per suite, and why. |
| `python -m tests.selection run --base REF [--head REF] [--suite S]` | Runs that plan here. Use it before landing a change, with the branch's base as `REF`. |
| `python -m tests.selection why TEST [--base REF]` | Shows a test's parts and own files and, with `--base`, why the change selects it or not. |

Use the checkout's Python (`.venv/bin/python`) for `run`, since it runs the tests.

## CI

`.github/workflows/tests.yml` runs on every pull request, once a week, and by hand. It picks the tests by what the
change can affect:

1. A `plan` job compares the change (base...head) with the map of Galaxia's parts, and lists the tests it selects for
   each job below.
2. Each job runs its list, or is skipped when the change can affect none of its tests.
3. A `gate` job passes when every job passed or was skipped. It is the one check to require.

| Job | What it runs |
|---|---|
| `python` | The selected tests of the Python suite (`tests/`), including the conformance suite, on Python 3.11, with Galaxia installed with its `dev` extra and built with `node build.mjs`. |
| `context` | The context side's selected tests (`tests/context/`) and the TypeScript plugins' tests, with Galaxia installed but not built. |
| `frontend` | Each selected package's types, unit tests and formatting (`typecheck`, `test`, `format:check`), and the repository's selected checks: the kit and SDK generated from the definition, lint, the builds, and the panels as served. |
| `desktop` | The desktop app's types and unit tests. |
| `browser` | The page's browser tests (`frontend/compositor/e2e/`) in Playwright, and the example app's browser tests (`tests/apps/notepad/`), run the way an app's own repository runs them. |
| `gate` | Passes when every other job passed or had nothing to run. |

The runs differ by what started them:

- **A pull request** runs the change's selected tests on Linux, with the browser tests in Chromium. A newer run of the
  same branch cancels an older one.
- **The weekly run** (Sundays at 05:17 UTC) runs every test: the browser tests in Chromium, Firefox and WebKit, and
  the context side on macOS too.
- **A manual run** (`workflow_dispatch`) takes a `base` and a `head` to compare, `full` to run every test as the weekly
  run does, and `update_screenshots`.

Full runs check Chromium's Linux screenshots (`frontend/compositor/e2e/*-snapshots/*-linux.png`); a pull request's run
ignores them. A manual run with "update screenshots" writes new ones as the run's artifact, for you to look over and
commit. Locally, `corepack pnpm e2e:update` in `frontend/compositor` does the same for Chromium.

The desktop app's browser tests run Electron against real platforms, so they need a Mac and are run by hand:
`python -m tests.selection run --suite desktop-e2e`.

Each app repository's CI checks Galaxia out with a read-only deploy key of Galaxia's repository (the secret
`GALAXIA_DEPLOY_KEY`), then installs it. See [Continuous integration](testing-an-app.md#continuous-integration) in
Testing an app.
