---
title: Developing Galaxia
---

This page is for developers working on Galaxia itself. It describes how the repository is laid out, how to set up a
checkout, how to run the platform on a scratch home without touching your own, and how to run the tests that CI runs.
To install and use Galaxia, see the [Quick start](../quickstart.md). To build an app for it, see
[Writing an app](writing-an-app.md).

## What Galaxia is made of

Galaxia runs coding agents (Claude Code, Codex, Antigravity, OpenCode and Pi) and the applications around them: the
platform, its apps, and the tools agents call. It is built on ag, its context manager, and on the harnesses'
classes, which hold everything Galaxia knows about each coding agent and how to start it (see
[Harnesses](harnesses.md)).

Galaxia is organized in two layers:

- **The agent layer** (`galaxia/agents/`) runs agents, keeps track of what each one is doing, coordinates them and
  reads the event log. Everything else reaches it through one interface, AgentAPI
  (`galaxia/agents/protocols/agent_api.json`, and the agent service's client). `tests/test_layers.py` checks that the
  application layer imports nothing else of it.
- **The application layer** (`galaxia/platform/`, `galaxia/sdk/`, `galaxia/testing/` and `frontend/`) is the
  platform, the host of its apps, and the tools agents call.

Galaxia ships its own first-party apps, which are parts of its screen, in `apps/`: among them Chat, the Sidebar,
Settings, the Monitor, Notifications, Groups and the Launcher. Its other apps (Files, Notes, Browser, LaTeX Editor,
DocWriter, Paper news, Slack and Terminal) are repositories of their own. They are listed in Galaxia's index of apps,
`galaxia/platform/index.toml`, and a new home's first run installs them from git. The file editor that Files and the
LaTeX Editor build on is a library of its own too.

## The repository's layout

```text
galaxia/                the Python package
  agents/               the agent layer
    execution/          what runs agents
      harnesses/        a folder and a class per harness: its facts, its adaptor and hook, its launch
      model_calls/      the path every model call takes: the relay, the hook base, the adaptor contract
      runtime/          the agents it runs: their terminals and headless processes, launching, answers, delivery
    context/            the context side: the context service and the context manager, the policies, the store,
                        the context sources
    knowledge/          what is known of agents, all of it derived from the log
    organization/       who belongs where: groups, scopes and names
    service/            the agent service: the agent layer in a process of its own, and AgentAPI's handlers
    model/              the typed records every part imports, among them the catalog of event types
    protocols/          the contracts between the parts, such as agent_api.json and context.json
    settings/           the home's settings (config.toml and each group's file), read in one place
  core/                 what both layers share: the home's layout, the supervisor, the log service
  platform/             the platform, in TypeScript (src/), and its build's outputs (dist/, static/, panel_kit/);
                        Galaxia's index of apps (index.toml), which the platform installs from
    protocols/          the contract between Galaxia and its apps, as data (the definition, the manifest's JSON
                        Schema, the capabilities, the contribution points), and its test vectors
  sdk/                  the Python SDK, installable alone (pip install galaxia/sdk): galaxia_app, the library a
                        Python app is written with, and galaxia_interface, the contract's Python (the wire's codecs,
                        the checks)
  testing/              what an app's own repository tests itself with (galaxia.testing)
  cli/                  the galaxia command
  utils/                libraries that belong to no layer: files, terminal, processes, imports
apps/                   Galaxia's first-party apps, shipped with it (apps/README.md lists them)
frontend/               the front end: one pnpm workspace, at the repository's root (pnpm-workspace.yaml)
  compositor/           the page the platform serves (React, TypeScript, Vite)
  desktop/              the desktop app: the page in a window of its own (Electron)
  packages/             the workspace's shared packages, among them:
    ui/                 Markdown, highlighting, LaTeX, the avatar stage, icons, live times
    tokens/             the theme as CSS variables, terminal colors too: one source for the page and kit.css
    protocol/           the protocol's core, environment-neutral (it runs in Node as in a browser)
    kit/                the panel kit (galaxia.js, kit.js, kit.css and their types), served at /_galaxia/
tests/                  the Python tests (the front end's own tests are in its packages)
  context/              the context side's and the harnesses' own tests: Python, the TypeScript plugins' (ts/),
                        and the harnesses' recorded fixtures (fixtures/harnesses/)
  selection/            the test selector CI runs
build.mjs               the front end's build
```

The front end's imports between packages are linted (`eslint.config.mjs`). The other developer pages go deeper into
parts of this tree: [The app protocol](app-protocol.md) for `galaxia/platform/protocols/`,
[Writing an app](writing-an-app.md) for `galaxia/sdk/`, `frontend/packages/app/` and `frontend/packages/kit/`, and
[Testing an app](testing-an-app.md) for `galaxia/testing/`.

## Set up a checkout

You need Python 3.11 or newer, Node.js 22.13 or newer, and Git. The front end uses pnpm through Corepack, which comes
with Node. Clone the repository as the [Quick start](../quickstart.md) shows, then, from its root:

```sh
python3 -m venv .venv && .venv/bin/pip install -e .   # Galaxia, with ag and the harnesses
node build.mjs                                         # the workspace installed; the platform and its page built
```

The `dev` extra adds what the checks need, pyright for `tests/test_types.py` and pycrdt for the live-document tests.
CI's Python job installs it:

```sh
.venv/bin/pip install -e ".[dev]"
```

### The build

`node build.mjs` installs the workspace's packages, as its one lockfile has them, and then builds:

- the platform's page, from `frontend/compositor/` into `galaxia/platform/static/`;
- the panel kit, from `frontend/packages/kit/` into `galaxia/platform/panel_kit/`;
- the panels and TypeScript backends of the apps Galaxia ships;
- the TypeScript platform, into `galaxia/platform/dist/platform.mjs`.

The platform runs the build itself as it starts, when the page, a panel or a backend is missing or older than its
source, for example on the first start or after a pull. So only those who use the platform need Node.

| Command | What it does |
|---|---|
| `node build.mjs` | installs the workspace's packages, then builds |
| `node build.mjs --if-needed` | builds only what is missing or older than its source |
| `node build.mjs --check` | says what is wrong with the build, in one line on stdout (nothing when nothing is) |
| `node build.mjs --ensure` | what the platform does as it starts: says what is wrong, then builds; exits 0 whatever happened |
| `--quiet` | keeps the steps' output back, and shows it only if one fails |

The build exits with 1 when it failed, and with 2 when there are no tools to build with (Node too old, or no pnpm).

## Run Galaxia on a scratch home

Every `galaxia` command works on one home: the folder `GALAXIA_HOME` names, else `~/.galaxia`, or the one
`--home DIR` names before the command. Your own home holds your real agents, their groups and their log. When you
work on Galaxia, run it on a scratch home, never on your own `~/.galaxia`:

```sh
.venv/bin/galaxia --home /tmp/scratch-home start --port 4700
.venv/bin/galaxia --home /tmp/scratch-home stop --all
```

The home's supervisor (`galaxia/core/supervisor/`) runs the platform: the agent service, which holds its agents'
terminals and starts the context server and the hook servers, and the web server. The platform's web server is the
TypeScript one, run on Node 22.13 or newer. The supervisor ends with its home: when the home's folder is gone, it
stops everything it runs.

Two environment variables help while you develop:

- `GALAXIA_AGENT_API=in-process` keeps the agents in the platform's own process, with no supervisor.
- `GALAXIA_STUB_HARNESS=1` runs a stub in place of every harness, so nothing real is started or resumed. A home
  marked as a copy (with a `copy.json` in it) always runs the stub.

### The galaxia command

| Command | What it does |
|---|---|
| `galaxia [start] [browser \| desktop] [--port N] [--no-open]` | starts the platform: the home's supervisor, unless it runs, and through it the log service, the agent service, the context and hook servers and the web server. It returns once the platform answers, and opens its page in the browser (the default) or in the desktop app, which it builds first (`galaxia/cli/desktop.py`); `--no-open` opens it nowhere. |
| `galaxia stop [--all]` | stops the web server; its agents go on running in the supervisor. With `--all`, it stops everything: the web server, the agent service, the context service, the hook servers and every agent. |
| `galaxia restart [--log] [--machines] [--agents] [--context] [--hooks] [--web]` | starts again what is named, on the code now on disk, and leaves the rest running (below). |
| `galaxia status` | shows what runs: the supervisor, each of its processes, and where the platform listens. It exits with 1 when no platform runs. |
| `galaxia home` | prints the home. |
| `galaxia config` | shows where the settings are, and what each harness resolves to. |
| `galaxia apps list` | lists the apps: those installed, those that couldn't load, and those to install. |
| `galaxia apps install <folder, git URL or name>` | installs an app, through the running platform, as its Apps page does. `uninstall <name>` and `update <name>` remove and update one. |
| `galaxia <harness> [what to ask]` | starts an agent of that harness (`claude`, `codex`, `antigravity`, `pi` or `opencode`) and attaches the terminal to it. |
| `galaxia actors`, `galaxia tasks`, `galaxia groups` | the platform's client commands, on this home and its running platform; each has its own `--help`. |

`galaxia restart` restarts what you name in this order, and starts the log service first wherever it doesn't run:

| Option | Restarts | What happens meanwhile |
|---|---|---|
| `--log` | the log service | writes wait for it; a model call meanwhile goes out unmanaged |
| `--machines` | the machines service | the links to other machines reconnect, and what runs there goes on |
| `--agents` | the agent service | its agents go on, and it takes them back as it starts |
| `--context` | the context service | |
| `--hooks` | the hook servers | a model call under way through one is cut |
| `--web` (the default) | the web server | its agents and their terminals go on; the page and panels reconnect |

After you change code, restart the part it runs in. For example, a change to a harness's hook takes effect after
`galaxia restart --hooks`.

### What a home holds

| Path | What it is |
|---|---|
| `config.toml` | the settings |
| `groups/<group>.toml` | each group's settings |
| `plugins/` | your own policies and harnesses, named in the settings by file |
| `log.db` | the log: events, their types and properties, and the withdrawn ones |
| `agents/` | the agent layer's own files: `agents.db`, `context.db` (the context side's tables), its logs |
| `galaxia.db` | the platform's records of groups and agents |
| `apps/` | the apps installed, each `<name>/` with its data folder (`data/`) |
| `run/` | what a running home has: sockets, pid and lock files, tokens, and `address.json`, where the platform listens |
| `logs/` | the processes' logs |

## Tests

Run these from the repository's root:

| Suite | Command |
|---|---|
| Python (all of `tests/`, the context side's tests included) | `cd tests && PYTHONPATH=.. ../.venv/bin/python -m unittest discover -s .` |
| The context side's tests alone (`tests/context/`) | `cd tests && PYTHONPATH=.. ../.venv/bin/python -m unittest discover -s context -t .` |
| The TypeScript plugins' tests (Node 22) | `node --test --experimental-strip-types --no-warnings tests/context/ts/*.test.ts` |
| The front end's packages: types, lint, unit tests | `corepack pnpm -r typecheck && corepack pnpm lint && corepack pnpm -r test` |
| The page's browser tests | `cd frontend/compositor && corepack pnpm e2e` |

The Python suite never runs on your own home, whatever your shell says (`tests/_suite_home`). As the suite starts, if
`GALAXIA_HOME` is unset or names a folder outside the temporary folder, it is set to a fresh home in the temporary
folder, which is removed when the process exits. A home you made in the temporary folder (with `mktemp -d`) is kept as
it is. The context side's tests use the same guard when they run alone.

A test listed in `tests/quarantine.toml` runs but fails nothing in CI.

### Only the tests a change can affect

CI runs only the tests a change can affect, and you can do the same locally. The selector maps Galaxia's parts to
their tests (`tests/selection/parts.toml`). From the repository's root:

| Command | What it does |
|---|---|
| `python -m tests.selection plan --base REF [--head REF]` | lists what the change `REF...head` selects, per suite, and why |
| `python -m tests.selection run --base REF [--head REF] [--suite S]` | runs that plan here: a check before landing a change, against the base it branched from |
| `python -m tests.selection why TEST [--base REF]` | shows a test's parts and own files, and with `--base`, why the change selects it or not |

Use the checkout's Python (`.venv/bin/python`) for `run`, since it runs the tests.

## CI

`.github/workflows/tests.yml` runs on every pull request, once a week, and by hand. It picks the tests by what the
change can affect:

1. A `plan` job reads the change (base...head) against the map of Galaxia's parts and lists, for each job below, the
   tests it selects.
2. Each job runs its list, or is skipped when the change can affect none of its tests.
3. A `gate` job passes when every job passed or was skipped that way. It is the one check to require.

| Job | What it runs |
|---|---|
| `python` | the selected tests of the Python suite (`tests/`), the conformance suite among them, on Python 3.11 with Galaxia installed with its `dev` extra and built with `node build.mjs` |
| `context` | the context side's selected tests (`tests/context/`) and the TypeScript plugins' tests, with Galaxia installed without the platform's build |
| `frontend` | each selected package's types, unit tests and formatting (`typecheck`, `test`, `format:check`), and the repository's selected checks: the kit and SDK generated from the definition, lint, the builds, the panels as served |
| `desktop` | the desktop app's types and unit tests |
| `browser` | the page's browser tests (`frontend/compositor/e2e/`) in Playwright, and the example app's browser tests (`tests/apps/notepad/`), run as an app's own repository runs its own |
| `gate` | passes when every other job passed or had nothing the change can affect |

Every platform a test starts is the TypeScript one. The runs differ by what started them:

- **A pull request** runs the change's selected tests, on Linux, with the browser tests in Chromium. A newer run of
  the same branch cancels an older one.
- **The weekly run** (Sundays at 05:17 UTC) runs every test: the browser tests in Chromium, Firefox and WebKit, and
  the context side on macOS too.
- **A manual run** (`workflow_dispatch`) takes a `base` and a `head` to compare, `full` for every test (as the weekly
  run), and `update_screenshots`.

The browser job checks Chromium's Linux screenshots (`frontend/compositor/e2e/*-snapshots/*-linux.png`) in full runs;
a pull request's run ignores them. A manual run with "update screenshots" writes them anew as the run's artifact, to
look over and commit. Locally, `corepack pnpm e2e:update` in `frontend/compositor` does the same for Chromium.

The desktop app's browser tests run Electron with real platforms, so they need a Mac and are run by hand:
`python -m tests.selection run --suite desktop-e2e`.

Each app repository's CI checks Galaxia out with a read-only deploy key of Galaxia's repository (the secret
`GALAXIA_DEPLOY_KEY`) and installs it, with ag and the harnesses. See [Testing an app](testing-an-app.md) for how an
app tests itself.
