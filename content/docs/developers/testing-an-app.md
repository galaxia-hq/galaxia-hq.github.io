---
title: Testing an app
---

This page shows how to test an app from its own repository against an installed Galaxia:

- unit tests against a fake Galaxia;
- a conformance check of the app's process;
- tests against a real platform on a test home;
- unit tests and a lint of the panel's code;
- browser tests with Playwright.

It assumes you have read [Writing an app](writing-an-app.md).

The example app Notepad, at `tests/apps/notepad` in Galaxia's repository, is set up this way. To start, copy its
`package.json`, `playwright.config.ts`, `tsconfig.json`, `.gitignore` and `e2e/` folder into your app's repository.

The tests treat the platform as a black box. Galaxia's server runs in its own process, and a test reaches it only from
outside: over HTTP (the page's routes and the app's own origin), over an app panel's connection, and over
[control routes](#control-routes) for anything else. So any server, the platform's own build or one named by
`GALAXIA_TEST_SERVER`, passes or fails the same tests.

## Install Galaxia

Install Galaxia into a venv in your app's repository. The platform needs Node 22.13 or newer on the PATH.

```sh
python -m venv .venv
.venv/bin/pip install "galaxia @ git+https://github.com/galaxia-hq/Galaxia"   # or: pip install -e ../galaxia
```

This installs:

- `galaxia_app`, the library you write the app with;
- `galaxia_interface`, the contract `galaxia_app` is built on (see [The app protocol](app-protocol.md));
- `galaxia.testing`, the test harness this page describes.

## Python tests

There are three levels of Python test, from the fastest.

### Unit tests, with no platform

`galaxia_app.testing.FakeGalaxia` runs the app's `setup(galaxia)` against an in-memory Galaxia, in the test's own
process. It checks each call against the app's manifest, as the platform does, and records what the app did. Notepad's
own tests, in `tests/apps/notepad/tests/test_notepad.py`, work this way. Run them from the app's folder with
`python -m unittest discover -s tests`, or from anywhere after `pip install -e .`.

```python
from galaxia_app.testing import FakeGalaxia
from notepad.backend import setup

with FakeGalaxia(setup, folder=".") as fake:
    inst = fake.open(folder="/tmp/x")
    fake.attach(inst, "c1")                                  # calls its on_attached handler
    fake.tool(inst, "add", {"text": "milk"}, caller="c1")
    assert fake.events("notepad.added") == [{"text": "milk"}]
    assert fake.request(inst, "GET", "count").json()["notes"] == 1
    panel = fake.panel_open(inst)                            # calls panels.on_open; returns the panel's id
    fake.request(inst, "POST", "remind", {"after": 5}, panel=panel)   # as that panel (Request.panel)
    fake.set_settings(remind_after="30")                     # as the Apps page does; calls on_change
```

- `fake.request(...)` returns a Response. `.json()` reads its body. A stream's items arrive as they come, with frames
  as `(head, data)` pairs.
- `fake.end_subscriptions()` ends every `events.subscribe` stream, as when the platform goes away. Handlers registered
  with `events.on` subscribe again.
- Set what the fake answers on `fake.home`, `fake.settings`, `fake.states` and `fake.panels`. If `setup` reads these as
  it starts, pass them to the constructor instead: `FakeGalaxia(setup, folder=".", data=..., home=...)`.

### The conformance check

The conformance check runs the app's process and checks it against the protocol:

```sh
python -m galaxia_app.conformance --app . -- python -m notepad.backend
```

### Tests against a real platform

`HomeBase` gives each test its own Galaxia home, removed after the test:

- `self.home` is the Galaxia home, and `self.ag_home` is the agent layer's home inside it (its `ag/` folder).
  `GALAXIA_HOME` points to the test's home while the test runs.
- The home has a group `g`, a Codex actor `c1` and a Claude Code actor `c2`.
- The Gatherer's model can't run: its CLI is set to a name that is on no PATH. Anything that would call it, such as
  History's task builds or records, fails at once, and your own `claude` or `codex` is never run.

`Platform(apps=[...])` starts a platform on that home, in its own process. It installs the app folders you give, and no
other apps apart from Galaxia's own (Settings, Chat, the Launcher). Its app index is empty, so it never contacts the
apps' repositories. The platform and its apps' processes stop before the home is removed (with `.within(self)`), when
you call `close()`, or at the latest when the test's process ends.

```python
import os
from galaxia.testing import Platform, HomeBase, Panel

class NotepadTest(HomeBase):
    def setUp(self):
        super().setUp()
        self.d = Platform(apps=[os.getcwd()]).within(self)       # stopped before the home is removed

    def test_a_note_kept_is_exported(self):
        inst = self.d.open("notepad", "g", self.tmp.name)            # as the page opens one
        self.d.tool("notepad", inst, "add", {"text": "milk"}, caller=None)   # as the user, from the panel
        status, body, _ = self.d.app_ask("notepad", inst, "GET", "export")   # the backend, on the app's origin
        assert (status, body) == (200, b"- milk\n")

    def test_a_tool_its_panel_answers(self):
        inst = self.d.open("notepad", "g", self.tmp.name, channel="c1")   # in c1's task, so c1 may use it
        with Panel(self.d, "notepad", inst) as p:
            p.handle("panel_tool", lambda args: "the user picked: milk")  # answers as the panel would
            with p.serving():                                        # reads the connection while the call waits
                got = self.d.panel_tool("notepad", inst, "picked", {}, caller="c1")
        assert got["content"][0]["text"] == "the user picked: milk"
```

#### What a Platform gives

Each of these is an HTTP call to the platform:

| Method | What it does |
|---|---|
| `d.ask(method, path, body)`, `d.get(path)`, `d.post(path, body)` | Calls the platform's own routes, as the page does. |
| `d.stream(path)` | Reads one of its server-sent event streams (`next(name)`, `close()`). |
| `d.origin(app)` | The app's own origin, `http://127.0.0.1:<port>`. |
| `d.open(app, group, folder, channel)` | Opens an instance, as the page does, and returns a `galaxia_app` `Instance`. |
| `d.instances(group, app)`, `d.agents_of(inst)` | The open instances, and the agents attached to one. |
| `d.app_ask(app, inst, method, path, body)`, `d.app_get(...)` | Calls the backend's `/api/<path>` on the app's own origin. |
| `d.tool(app, inst, tool, args, caller="c1")` | Calls a tool as agent `caller`, which must be allowed to use the instance, the way the tool gateway does. With `caller=None`, the user calls it from the panel, and `panel=` gives that panel's id. |
| `d.panel_tool(app, inst, tool, args, caller, wait)` | Calls a tool that the app's open panels answer. In a test, a `Panel` answers it. |
| `d.set_settings(app, **values)` | Sets the app's settings, as the Apps page does, and tells its backend and panels. |
| `d.in_task(inst, "c1")` | Puts the instance in agent c1's task, as the page's Attach does, so c1 may use it. For an app whose access is `"task"`. |
| `d.events(app, inst, types, channel)` | The app's events that it may read, after its records are written. |
| `d.guard(group, channel, path)` | What the app's edit guard tells an agent about to change `path` with its own tools (`None`: nothing). |
| `d.backend_pid(app)` | The backend's process id. Starts the backend if it isn't running. |
| `d.data_folder(app)` | The app's data folder, `<home>/apps/<app>/data`, as `galaxia.data.folder()` returns it, created if needed. `self.data_folder(app)` on `HomeBase` gives the same path, for a test that puts files there before a platform starts. |
| `s = d.schedules()` | Runs the app's `[[schedules]]` as the platform does, on the test home's clock. `s.tick(at)` runs each schedule due at `at` and returns their names (`"<app>/<schedule>"`). `s.state[name]["last"]` is the outcome of a schedule's last run (`ok`, ...). The first tick only records the time, so each schedule runs from its next due time. |
| `d.adopt_actors(rows)` | Attaches the actors an app started to their instances, as the platform does when it starts. Each row is a session as the agent layer lists it, `{session_id, gatherer, cwd, role}`, with the role `{"<app>": "<instance id>"}`. |
| `d.desktop_token()` | The token the desktop app connects to `/api/desktop` with, for a test that plays the desktop app. |

#### Options

- `Platform(..., live_updates=True)`: each change of the home wakes the streams, not only their keep-alive.
- `Platform(..., clock_behind=S)`: holds the platform's clock, and its apps' clocks, S seconds behind the computer's.
- `Platform(first_run=True)`: runs the home's first start as `galaxia start` does, installing the index's default apps
  in the background. Use it to test the installer.

The server inherits the test's environment, so anything a test sets in `os.environ` before the platform starts reaches
the app's process. Use this for a fake outside service, for example, or for the clock (`GALAXIA_CLOCK_BEHIND`). The
server's output is shown once it stops (`d.log`).

#### Other helpers

`galaxia.testing` also has:

- `Panel(d, app, inst)`: a panel's connection that the test drives by hand, to make the calls the panel makes.
    - `p.call("requests.stream", {"path": ...})`, then `p.item(stream)`, reads a stream of frames.
    - `p.call("ui.on_message")` is a stream of what the backend tells its panels.
    - `p.handle(name, fn)` answers the platform's calls of a handler. `with p.serving():` reads the connection in a
      thread while a call waits.
    - `p.asked("settings_changed")` returns the args of the next such call.
    - `p.id` and `p.headers` are what the panel's requests carry.
- `Panel.page(d)`: the page's own connection (the compositor's), which makes system-tier calls as the page's `galaxia`
  does.
- `installed(folders)`: a folder to put in `GALAXIA_APPS_PATH`, so that a platform finds those app folders installed.
- `write_app`, which writes an app's folder (its `app.toml`, backend file and panel page), and `until`, which waits
  until a condition holds.

## How the platform runs under test

The harness runs the server the way `galaxia start` does. The test home's supervisor, which the harness starts and
stops, runs the home's log service, its agent service (agents and their terminals), and the server as the home's web
service. The server is Galaxia's platform, run on Node 22.13 or newer and built first in a checkout that lacks the
build, or the command in `GALAXIA_TEST_SERVER`, as shell words. The harness passes it these flags:

```text
--home <the test's home (Galaxia's)> --host 127.0.0.1 --port 0 --no-open --agents supervised --no-build
--no-first-run (or --first-run) --no-live-updates (or --live-updates) --ready-file <a file> --test-control
[--clock-behind S]
```

- The harness waits for the server to write its address (`http://127.0.0.1:<port>`) to the ready file.
- To stop the server, the harness has the supervisor send it a SIGTERM. The server stops its apps' processes and exits,
  and is killed after 30 s. The harness then closes the supervisor's standard input, which ends everything else.
- The server exits once the supervisor is gone (it watches `GALAXIA_SUPERVISOR_PID`), and its exit ends everything.

The server's environment is the test's, with these set:

| Variable | Value |
|---|---|
| `GALAXIA_HOME` | The test's home. |
| `GALAXIA_APPS_PATH` | The apps installed. |
| `GALAXIA_APPS_INDEX` | Empty, for no index, unless the test names one. |

The browser tests' `serve` command starts the server the same way, with `--port N --clock-behind S`.
`serve --home H --as-is` serves an existing home as it is, on the computer's clock, without building a test home there.

### The system tier

For what no route answers, such as an agent's pane (sending a message, answering a question, a terminal), arranging
the home, or starting an app with its agent, a test calls the system tier on the page's own connection. In Python,
`d.system()` returns a `System`. From another language, run `python -m galaxia.testing.system --port N <call> [JSON]`.

### Control routes

The server answers what no page, app or agent route gives on its control routes. It serves them only when started with
`--test-control`; otherwise each answers "not found". Like every route, they answer only this machine. They are the
harness's contract with any server it tests.

| Route | What it does |
|---|---|
| `POST /_test/call {app, gatherer, instance, tool, args, caller?, panel?, folder?, harness?, wait?}` | Calls a tool as the tool gateway does for agent `caller` of the group, with no server session needed. With `caller` null, the user calls it from the panel. Returns MCP's result. `wait` is how many seconds a tool that a panel answers waits for a panel to open. |
| `POST /_test/flush {}` | Writes the apps' pending records. |
| `POST /_test/backend {app}` | Starts the app's backend if it isn't running, and returns `{pid}` (null if it runs in the server's own process). |
| `POST /_test/adopt {rows}` | Attaches the actors an app started to their instances, as the server does when it starts. |
| `POST /_test/schedules {groups, now}` | From now on, only the test drives the apps' schedules, starting afresh. |
| `POST /_test/schedules/tick {at, now?}` | Runs each schedule due at time `at`, and returns `{ran}`. |
| `GET /_test/schedules` | Returns `{state}`, what the server keeps of each schedule. |

A test reads everything else from the home, whose layout is part of the server's contract too: an app's data folder
(`<home>/apps/<app>/data`) and the desktop app's token (`<home>/desktop-token`).

## Panel unit tests

`FakeGalaxia`, from `@galaxia/kit/testing`, is an in-memory `galaxia` object for unit tests of a panel's code. It has
the same calls and types as a panel's real object, public and system tier, generated from the protocol definition as
`galaxia.js` is. It runs wherever the panel's tests run: Vitest, jsdom or Node. `@galaxia/kit` is a package of
Galaxia's own workspace and isn't published on npm.

```ts
import { FakeGalaxia } from "@galaxia/kit/testing";

const fake = new FakeGalaxia({
  manifest: { name: "notes", label: "Notes", capabilities: { notify: true }, events: [{ name: "notes.added" }] },
  attached: ["c1"],
});
const galaxia = fake.galaxia; // what the panel's code is given
fake.answers["agents.list"] = [{ channel: "c1", name: "Ada" }]; // a call's answer: a value,
fake.answers["agents.state"] = ({ channel }) => ({ status: "running" }); // or a function of its args (throw to refuse)
await runThePanel(galaxia);
fake.made("notices.send"); // the args of each such call, in order: [{title, text, ...}]
fake.calls; // every call, by its definition name: [{call, args}]
fake.refused; // what the platform would have refused: [{call, kind, message}]
```

### Calls are checked as the platform checks them

Each call goes through the protocol's capability check, as on the server. It checks the manifest's capabilities, the
agents attached, the call's arguments and their types, and that only a first-party app reaches the system tier. A
refused call rejects with a `GalaxiaError` of its kind (`refused`, `invalid` or `not_found`), as it would in a real
panel.

### Options

| Option | Meaning |
|---|---|
| `manifest` | The app's `app.toml` as data (`name`, `label`, `capabilities`, `events`). If left out, the fake plays a first-party Galaxia app that asks for every system capability. With `null`, every call is allowed, but its arguments are still checked. |
| `firstParty` | Whether the app ships with Galaxia, which the system tier requires. |
| `instance` | The instance the panel shows (`galaxia.instance`: app, label, group `"g"`, id `"i1"`, ...). With `null`, there is none. |
| `attached` | The channels of the agents attached to it. `agents.attach` and `agents.detach` change `fake.attached`. |
| `calls` | The calls the platform serves, as its hello lists them. Any other call is refused as `not_found`. By default: every public call a panel makes, plus, for a first-party app, the system-tier calls of the system capabilities it asks for. |
| `answers` | Each call's answer, by its name in the definition. You can also set `fake.answers[...]` as the test goes. |

### Default answers

When the test gives no answer, the fake answers:

| Call | Default answer |
|---|---|
| `agents.attached` | The agents attached. |
| `agents.state` | An idle agent. |
| `events.insert` | Keeps the rows in `fake.rows`, which `events.read` and `events.subscribe` return, so `galaxia.events.on` works. |
| `notices.send` | An id. |
| `settings.get` | `fake.settings`. |
| `config.look` (system tier) | The `theme` and `avatars` asked for, or else `"system"` and `"acting"`. |
| `notify.leave` (system tier) | `"default"`. |
| any other call | An empty value of the type its definition gives: `null`, `{}`, `[]`, `""`, `0` or `false`. |

`galaxia.request(path)` rejects unless `fake.answers.request` answers it, as `fn({path, body, options})`.

### Streams

The fake keeps each stream a call opens, with its arguments, and the test pushes items into it. This example uses
`agents.terminal`, a system-tier stream:

```ts
const s = galaxia.system.agents.terminal("c1", 80, 24, { open: true }); // as the panel opens it
fake.stream("agents.terminal").args; // the newest open stream's args: {channel: "c1", cols: 80, rows: 24, open: true}
fake.push("agents.terminal", { data: bytes, at: 3, reset: true }); // an item to each open stream of the call
fake.stream("agents.terminal").end(failure("gone", "...")); // ends it from Galaxia's side, failed or not
fake.streams("agents.terminal")[0].closed; // true once either side ended it
fake.onStream("agents.view", (s) => s.push(view)); // runs for each stream as it opens
```

For a stream, `answers[call]` is its first item, or a function `fn(args, stream)` that pushes the items itself. Like
Galaxia's page, the fake gives the current value first on `ui.theme`, `ui.selection`, `ui.mode` and the system tier's
`layout.watch`.

### Handlers

The fake calls the handlers a panel registers, as Galaxia would:

| Method | What it does |
|---|---|
| `fake.tool(name, args, caller)` | Calls a tool the panel answers, and returns its result, `{content, isError}`. |
| `fake.intent(kind, data)` | Sends an intent. |
| `fake.link(form, values, part)` | Opens one of the app's links. |
| `fake.noticeOpened(where, id)` | Reports that a notice was opened. |
| `fake.setSettings(values)` | Keeps the settings, and tells `settings.onChange`. |
| `fake.dropOn(item, x, y)` | Drops something on the panel, and returns its `ui.onDrop` handler's answer: whether it took it. |

`galaxia.ui.followPress` is the kit's real implementation, and works on the panel window's pointer events.
`fake.released()` plays Galaxia's page reporting that the mouse button went up outside the panel's frame, which ends
every press the panel follows.

### The connection

To test how a panel reconnects after the platform restarts, use `fake.drop()` and `fake.reopen()`. `fake.drop()` ends
each open stream as `"gone"` and fails every call the same way. `fake.reopen()` opens the connection again and tells
whatever waits for it. `events.on`, for example, subscribes again from where it was.

## Panel lint

`python -m galaxia.testing.lint_panels` lints the app's panel with ESLint's recommended rules. Run it in the app's
folder, or pass `--app FOLDER`. It checks:

- the scripts of `panel/index.html`, which share one scope;
- the panel's ES modules, checking each import against what the named module exports, including the panel kit's
  modules as this Galaxia serves them.

It runs Node on `lint_panels.mjs`, which loads ESLint from the app's own `node_modules`. Add `eslint`, `@eslint/js` and
`globals` as dev dependencies, at the versions Galaxia's frontend uses.

If the app's backend serves a library's panel code, as with galaxia-fileedit's at `/api/fileedit/`, pass
`--served URL=FOLDER`. The lint then checks the library's modules, where they are installed, for what the panel imports
from them:

```sh
python -m galaxia.testing.lint_panels --served "/api/fileedit/=$(python -c 'import galaxia_fileedit; print(galaxia_fileedit.PANEL)')"
```

In the library's own repository, `--modules FOLDER` lints its modules themselves, each as an ES module of a page with
the panel kit.

## Browser tests with Playwright

`galaxia.testing.serve` serves a test home for Playwright, with your app installed and the server in its own process
as above:

```sh
python -m galaxia.testing.serve --app . --port 47931
```

The home has a group `demo`, a Claude Code actor that the list shows as "Parser fixes", and a Codex actor shown by its
last request. They are stored at a fixed time, and the platform's clock is an hour later (`AT` and `NOW` in the
helpers). The apps' processes use that clock too (`GALAXIA_CLOCK_BEHIND`, and `galaxia_app`'s `held_clock`), so every
run draws the same page.

### Setting up

Galaxia ships its Playwright helpers. `python -m galaxia.testing.e2e_path --link e2e/galaxia` makes `e2e/galaxia` a
link to them, wherever Galaxia is installed. They load Playwright from the app's own `node_modules`. Set up the app's
repository in these steps.

**Step 1: `package.json`.** Add `@playwright/test` as a dev dependency, at the version in Galaxia's
`frontend/compositor/package.json`. Then run `npm install` and `npx playwright install chromium firefox webkit`.

**Step 2: `playwright.config.ts`.** Link the helpers when the config loads, and start the platform as its `webServer`:

```ts
const PYTHON = process.env.GALAXIA_PYTHON || "python3";
execFileSync(PYTHON, ["-m", "galaxia.testing.e2e_path", "--link", "e2e/galaxia"]);
export default defineConfig({
  testDir: "e2e",
  workers: 1,
  projects: [/* chromium, firefox, webkit */],
  webServer: { command: `${PYTHON} -m galaxia.testing.serve --app . --port ${PORT}`,
               url: `http://127.0.0.1:${PORT}/api/home` },
  use: { baseURL: `http://127.0.0.1:${PORT}` },
});
```

**Step 3: `tsconfig.json`.** Set `"preserveSymlinks": true`, so that the type checker finds Playwright for the linked
helpers.

**Step 4: `.gitignore`.** Add `e2e/galaxia`.

**Step 5: the specs.** Import the helpers from the link:

```ts
import { appFrame, appOrigin, expect, test } from "./galaxia/test";
import { CLAUDE, GATHERER, openActor } from "./galaxia/home";
```

**Step 6: run them.** Run the tests with `GALAXIA_PYTHON=.venv/bin/python npx playwright test`. For one engine, add
`--project=firefox`.

### The helpers

**`test.ts`.** Its `test` fails a test whose page threw, and closes the apps the test opened once it ends. It also has:

- `appOrigin`, `appFrame`, `closePanel`, `panelMenu`, `attachTo`, `fakePanelSocket`, `caretAt` and `modKey`;
- `skipIn` and `fixmeIn`, for a test that can't run in an engine, or a bug known there;
- `oneProcess`, called at the top of a spec file, which runs its tests in a Chrome that keeps every frame in the page's
  process. Use it for tests whose pointer moves from one frame to another, such as hovering a Sidebar row and then its
  card. Playwright's pointer can't do that across Chrome's processes when one of the frames is an app;
- `desktopApp`, which plays the desktop app in the page, for testing a panel's native pages. It reports where the page
  asked to place them and which still pictures the panel drew, and sends a still picture;
- `holdCalls`, which holds the calls a panel makes over its own connection. The test answers the calls that would
  message or start an actor, since the test home's actors have no terminal to type into, or refuses them with
  `throw new Refusal("busy", ...)`. It can also change the platform's answers to other calls on their way back.

```ts
const held = await holdCalls(page, { "agents.send": (args) => ({ channel: args.channel }) });   // before it opens
// ... the panel sends ...
expect(held.map((c) => c.args.text)).toEqual(["hello"]);
```

**The page's own connection.** The page's WebSocket, `/_galaxia/ws`, carries the compositor's system-tier calls. `test`
routes it through the test from the page's start, with `pageRouted` from `connection.ts`. Two routes of one WebSocket
don't combine, so `fakePanelSocket` adds to that same route. Helpers called after the page opens use the connection the
page already has:

- `pageHomeAs` makes the home the page follows (`home.watch`) and reads (`home.read`) the one the test gives. With
  `{ still: true }`, the home stays as it was at its first read, as on a page load, and the platform's changes aren't
  passed on.
- `opensAs` handles the page's opening of an app's instance (`apps.open`). The test answers each one, passes it on with
  its own arguments, or passes it on unchanged.
- `appsListedAs` changes the page's lists of the apps found and of a group's instances (`apps.list`) on their way back.
- For any other call, use `pageRouted(page)`'s `calls`, `changes` and `replies`.

The page doesn't read `/api/home`, `/api/stream` or `/api/apps` for these, so fake the calls, not those routes.

```ts
await opensAs(page, (args, go) => {
  if (args.app !== "files" || args.folder) return false;               // passed on unchanged
  go.pass({ ...args, folder: repo });                                  // passed on with the test's folder
  return true;
});
```

**`home.ts`** has the home's actors, `open` and `openActor`.

**`app-panels.ts`** has `alone`, which opens an app with no agent of its own, and `pickTheme`, which picks the page's
theme in Settings, as the user does.

**`tree.ts`** fakes the list's tree: the home's `nodes` (folders, tasks, and groups' places, titles and hidden marks)
and its `items`, the node that each actor (by its channel) and each app window (as `app:<instance id>`) is under.

- Its builders change a home, or a group's `apps.list` answer, in place: `inTask` (a task and what is in it),
  `inFolder` (a folder and what is filed in it), `withGroup` (a group's place, title and hidden mark) and `withNodes`
  (any nodes and items).
- `treeAs` puts the tree where the page reads it, before the page opens. The page reads the tree both from the home it
  follows and from each group's `apps.list`, and keeps the newer one (by its `now`), so `treeAs` changes both.
- `treeNow` returns the tree in the shape of a change to it (`nodes`, `items`, `now`), for a test that answers a
  `tree.*` call itself.

```ts
import { appItem, inTask, treeAs } from "./galaxia/tree";
await treeAs(page, (tree) => inTask(tree, 99, [channel, appItem(instance)]));   // the actor and the app in one task
```

## Continuous integration

An app repository's CI workflow, like those of Notes and the Browser, checks Galaxia out beside the app at
`../galaxia` and sets it up before the app's own steps. It needs Python 3.11 or newer, and Node 22 with corepack
enabled (for pnpm):

```sh
pip install -e ../galaxia                    # Galaxia from its checkout; no extras needed
(cd ../galaxia && node build.mjs)            # builds the platform, its page, the panel kit and the shipped apps
pip install -e .
pnpm install --frozen-lockfile
pnpm exec playwright install --with-deps chromium firefox webkit
```

Then it runs the checks on this page: the Python tests, the conformance check, the panel lint
(`python -m galaxia.testing.lint_panels`) and the browser tests (`GALAXIA_PYTHON=python pnpm e2e`).

If you install Galaxia from its repository URL as a wheel instead, the build is already in it, as long as Node and
pnpm were available when the wheel was built. Galaxia runs the Notepad example's browser tests the same way.

## What the harness doesn't cover

An app that talks to the outside world, such as a web API, fakes it in its own tests. The backend runs in its own
process, so it should read where its fake is from its environment, which the platform passes on. For example, Slack's
backend reads a fake Slack client from `SLACK_FAKE=<a .py file or module>:<class>`, and Paper news reads a file of
arXiv pages from `PAPER_NEWS_ARXIV`. Each app's `playwright.config.ts` sets its own variables before the platform
starts.
