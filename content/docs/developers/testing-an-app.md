---
title: Testing an app
---

This page shows how an app's own repository tests the app against an installed Galaxia: unit tests against a fake
Galaxia, a conformance check of the app's process, tests against a real platform on a home of the test's own, unit
tests of the panel's code, a lint of the panel's code, and browser tests with Playwright. It is for developers of
Galaxia apps who have read [Writing an app](writing-an-app.md).

The example app Notepad, at `tests/apps/notepad` in Galaxia's repository, is set up this way. To start, copy its
`package.json`, `playwright.config.ts`, `tsconfig.json`, `.gitignore` and `e2e/` folder into your app's repository.

The platform is a black box to these tests. Galaxia's server runs in a process of its own, and a test reaches it only
the way anything else does: over HTTP (the page's routes and the app's own origin), over an app panel's connection,
and, for what no such route gives, over its control routes (see
[How the platform runs under test](#how-the-platform-runs-under-test)). Nothing of the server's is in the test's
process, so any server, whether the platform's own build or another one named by `GALAXIA_TEST_SERVER`, passes or
fails the same tests.

## Install Galaxia

Install Galaxia into the app repository's own environment, a venv. Its platform runs on Node 22.13 or newer, which
must be on the PATH.

```sh
python -m venv .venv
.venv/bin/pip install "galaxia @ git+<Galaxia's repository URL>"   # or, from a checkout beside the app: pip install -e ../galaxia
```

This installs `galaxia_app`, the library the app is written with (and `galaxia_interface`, the contract it is built
on; see [The app protocol](app-protocol.md)), and `galaxia.testing`, the test harness this page describes.

## Python tests

There are three levels of Python test, from the fastest.

### Unit tests, with no platform

`galaxia_app.testing.FakeGalaxia` gives the app's `setup(galaxia)` an in-memory Galaxia, in the test's own process. It
checks each call against the app's manifest, as the platform does, and records what the app did. Notepad's own tests,
`tests/apps/notepad/tests/test_notepad.py`, are tests of this kind. Run them from the app's folder with
`python -m unittest discover -s tests`, or from anywhere after `pip install -e .`.

```python
from galaxia_app.testing import FakeGalaxia
from notepad.backend import setup

with FakeGalaxia(setup, folder=".") as fake:
    inst = fake.open(folder="/tmp/x")
    fake.attach(inst, "c1")                                  # its on_attached handler told
    fake.tool(inst, "add", {"text": "milk"}, caller="c1")
    assert fake.events("notepad.added") == [{"text": "milk"}]
    assert fake.request(inst, "GET", "count").json()["notes"] == 1
    panel = fake.panel_open(inst)                            # its panels.on_open: the panel's id
    fake.request(inst, "POST", "remind", {"after": 5}, panel=panel)   # as that panel asked (Request.panel)
    fake.set_settings(remind_after="30")                     # as the Apps page sets them: its on_change told
```

- `fake.request(...)` answers a Response. `.json()` reads its body; a stream's items come as they come, with frames
  as `(head, data)`.
- `fake.end_subscriptions()` ends every `events.subscribe` stream, as the platform going away does. Whatever follows
  them (`events.on`) subscribes again.
- What the fake answers is set on it: `fake.home`, `fake.settings`, `fake.states` and `fake.panels`. For a `setup`
  that asks for these as it starts, give them to the constructor: `FakeGalaxia(setup, folder=".", data=..., home=...)`.

### The conformance check

The conformance check runs the app's own process and checks it against the protocol:

```sh
python -m galaxia_app.conformance --app . -- python -m notepad.backend
```

### Tests against a real platform

`HomeBase` gives each test a Galaxia home of its own, which is removed after the test:

- `self.home` is the Galaxia home, and `self.ag_home` is the agent layer's home inside it (its `ag/` folder).
  `GALAXIA_HOME` is the test's home while the test runs.
- The home has a group `g`, a Codex actor `c1` and a Claude Code actor `c2`.
- Its model's CLIs are set to a name that is on no PATH. Whatever would run the Gatherer's model (History's task
  builds, records) fails at once, as on a machine with neither CLI, and the user's own `claude` or `codex` is never
  run.

`Platform(apps=[...])` starts a platform on that home, in a process of its own. The app folders given are installed,
and no other apps but Galaxia's own (Settings, Chat, the Launcher). Its app index is read as empty, so nothing reaches
the apps' repositories. The platform is stopped, with its apps' processes, before the home is removed
(`.within(self)`) or when you call `close()`, and in any case once the test's process is gone.

```python
import os
from galaxia.testing import Platform, HomeBase, Panel

class NotepadTest(HomeBase):
    def setUp(self):
        super().setUp()
        self.d = Platform(apps=[os.getcwd()]).within(self)       # stopped before the home goes

    def test_a_note_kept_is_exported(self):
        inst = self.d.open("notepad", "g", self.tmp.name)            # as the page opens one
        self.d.tool("notepad", inst, "add", {"text": "milk"}, caller=None)   # the user's call, from its panel
        status, body, _ = self.d.app_ask("notepad", inst, "GET", "export")   # its backend, on its own origin
        assert (status, body) == (200, b"- milk\n")

    def test_a_tool_its_panel_answers(self):
        inst = self.d.open("notepad", "g", self.tmp.name, channel="c1")   # in c1's task: c1 may use it
        with Panel(self.d, "notepad", inst) as p:
            p.handle("panel_tool", lambda args: "the user picked: milk")  # as its panel answers one
            with p.serving():                                        # (read in a thread while the call waits)
                got = self.d.panel_tool("notepad", inst, "picked", {}, caller="c1")
        assert got["content"][0]["text"] == "the user picked: milk"
```

#### What a Platform gives

Each of these is an HTTP call to the platform:

| Method | What it does |
|---|---|
| `d.ask(method, path, body)`, `d.get(path)`, `d.post(path, body)` | Calls the platform's own routes, as its page calls them. |
| `d.stream(path)` | Reads one of its streams of server-sent events as they come (`next(name)`, `close()`). |
| `d.origin(app)` | The app's own origin, `http://127.0.0.1:<its port>`. |
| `d.open(app, group, folder, channel)` | Opens an instance, as the page opens one, and returns `galaxia_app`'s `Instance`. |
| `d.instances(group, app)`, `d.agents_of(inst)` | The open instances, and the agents attached to one. |
| `d.app_ask(app, inst, method, path, body)`, `d.app_get(...)` | Calls its backend's `/api/<path>`, on the app's own origin. |
| `d.tool(app, inst, tool, args, caller="c1")` | Calls its tool as agent `caller` (one that may use the instance), as the tool gateway calls it. With `caller=None`, the user calls it from its panel (`panel=` gives that panel's id). |
| `d.panel_tool(app, inst, tool, args, caller, wait)` | Calls a tool that its panel answers, asking its open panels (a `Panel` of the test's answers it). |
| `d.set_settings(app, **values)` | Sets its settings, as the Apps page sets them; its backend and its panels are told. |
| `d.in_task(inst, "c1")` | Puts the instance in agent c1's task, as the page's Attach does, so c1 may use it (for an app whose access is `"task"`). |
| `d.events(app, inst, types, channel)` | Its events, as it may read them, after its records are written. |
| `d.guard(group, channel, path)` | What its edit guard says to an agent about to change `path` with its own tools (`None`: nothing). |
| `d.backend_pid(app)` | Its backend's process id, starting the backend if it wasn't running. |
| `d.data_folder(app)` | Its data folder, made, as `galaxia.data.folder()` answers it: `<home>/apps/<app>/data`. `self.data_folder(app)` (on `HomeBase`) says where it is, for a test that puts files there before a platform starts. |
| `s = d.schedules()` | Its `[[schedules]]`, as the platform runs them, on the test home's clock. `s.tick(at)` runs each schedule due at `at` and returns their names (`"<app>/<schedule>"`); `s.state[name]["last"]` is what came of one (`ok`, ...). The first tick only notes the time; each schedule runs from its next time on. |
| `d.adopt_actors(rows)` | Attaches actors that an older version of the app started to their instance, as the platform does as it starts. Each row is a session as the agent layer lists it, `{session_id, gatherer, cwd, role}`, with the role `{"<app>": "<instance id>"}`. |
| `d.desktop_token()` | What the desktop app connects to its link (`/api/desktop`) with, for a test that plays the desktop app. |

#### Options

- `Platform(..., live_updates=True)`: its streams are woken by each change of the home, not by their keep-alive alone.
- `Platform(..., clock_behind=S)`: its clock, and its apps' clocks, are held S seconds behind the computer's.
- `Platform(first_run=True)`: makes the home's first run as `galaxia start` does, with the index's default apps
  installed in the background (for a test of the installer).

The server's environment is the test's, so what a test sets in `os.environ` before the platform starts reaches the
app's process: an app's fake outside service, for example, or its clock (`GALAXIA_CLOCK_BEHIND`). What the server
printed is shown once it stops (`d.log`).

#### Other helpers

`galaxia.testing` also has:

- `Panel(d, app, inst)`: a panel's own connection, driven by hand, to make the calls the panel makes, as the panel.
    - `p.call("requests.stream", {"path": ...})`, then `p.item(stream)`, reads a stream of frames.
    - `p.call("ui.on_message")` is a stream of what its backend tells its panels.
    - `p.handle(name, fn)` answers the platform's calls of a handler, and `with p.serving():` reads the connection in
      a thread while a call waits.
    - `p.asked("settings_changed")` gives the next such call's args.
    - `p.id` and `p.headers` are what its requests carry.
- `Panel.page(d)`: the page's own connection (the compositor's), which calls the system tier as the page's `galaxia`
  does.
- `installed(folders)`: a folder to name in `GALAXIA_APPS_PATH`, so that a platform finds those app folders installed.
- `write_app`, which writes an app's folder (its `app.toml`, its backend's file and its panel's page), and `until`,
  which waits for a test to come true.

## How the platform runs under test

The harness runs the server under test the way `galaxia start` runs a platform. The test home's supervisor, started by
the harness and ended with it, runs the home's log service, its agent service (its agents and their terminals) and, as
the home's web service, the server. The server is Galaxia's platform (its bundle, run on Node 22.13 or newer, and
built first in a checkout where it is missing) or the command that `GALAXIA_TEST_SERVER` gives, as shell words. Either
is followed by these flags:

```text
--home <the test's home (Galaxia's)> --host 127.0.0.1 --port 0 --no-open --agents supervised --no-build
--no-first-run (or --first-run) --no-live-updates (or --live-updates) --ready-file <a file> --test-control
[--clock-behind S]
```

- The harness waits for the server to write its address (`http://127.0.0.1:<port>`) to the ready file.
- It stops the server through the supervisor with a SIGTERM: the server stops its apps' processes and then ends, and
  is killed after 30 s. The harness then closes the supervisor's standard input, which ends everything else.
- The server ends once the supervisor is gone (its lifeline is `GALAXIA_SUPERVISOR_PID`), and the server's end ends
  everything.

The server's environment is the test's, with these set:

| Variable | Value |
|---|---|
| `GALAXIA_HOME` | The test's home. |
| `GALAXIA_APPS_PATH` | The apps installed. |
| `GALAXIA_APPS_INDEX` | Empty, for no index, unless the test names one. |

The browser tests' `serve` command starts the server the same way, with `--port N --clock-behind S`.
`serve --home H --as-is` serves a home that already exists as it is: `serve` doesn't build a test home there, and the
clock is the computer's.

### The system tier

What no route answers, such as an agent's pane (a message sent, a question answered, a terminal), the home arranged,
or an app started with its agent, a test asks of the system tier, on the page's own connection. In Python that is
`d.system()`, a `System`; from another language, `python -m galaxia.testing.system --port N <call> [JSON]`.

### Control routes

What no route of the page's, an app's or an agent's gives, the server answers on its control routes. It serves them
only when started with `--test-control`; otherwise any platform answers each of them with "not found". Like every
route, they answer only this machine, by name. They are the harness's contract with any server it tests.

| Route | What it does |
|---|---|
| `POST /_test/call {app, gatherer, instance, tool, args, caller?, panel?, folder?, harness?, wait?}` | Calls a tool as the tool gateway calls one for agent `caller` of the group, with no session of the server's needed; or, with `caller` null, as the user calls it from its panel. Returns MCP's result. `wait` is the seconds that a tool its panel answers waits for a panel to be open. |
| `POST /_test/flush {}` | Writes the apps' records handed to be written so far. |
| `POST /_test/backend {app}` | Starts its backend, if it wasn't running, and returns `{pid}` (null: in the server's own process). |
| `POST /_test/adopt {rows}` | Attaches actors that an older version of an app started to their instances, as the server does as it starts. |
| `POST /_test/schedules {groups, now}` | From now on, the apps' schedules are looked at by the test alone, afresh. |
| `POST /_test/schedules/tick {at, now?}` | Looks once at time `at`, doing each run that is due then, and returns `{ran}`. |
| `GET /_test/schedules` | Returns `{state}`, what the server keeps of each schedule. |

The rest a test reads from the home, whose layout is part of the server's contract too: an app's data folder
(`<home>/apps/<app>/data`) and the desktop app's token (`<home>/desktop-token`).

## Panel unit tests

The panel kit's `FakeGalaxia`, from `@galaxia/kit/testing`, is an in-memory `galaxia` object for the unit tests of a
panel's code. It has the same calls and types as a panel's object, for both the public contract and the system tier,
built from the definition just as `galaxia.js`'s are. It runs wherever the panel's tests do: Vitest, jsdom or Node.
For now `@galaxia/kit` is a package in Galaxia's own workspace.

```ts
import { FakeGalaxia } from "@galaxia/kit/testing";

const fake = new FakeGalaxia({
  manifest: { name: "notes", label: "Notes", capabilities: { notify: true }, events: [{ name: "notes.added" }] },
  attached: ["c1"],
});
const galaxia = fake.galaxia; // what the panel's code is given
fake.answers["agents.list"] = [{ channel: "c1", name: "Ada" }]; // a call's answer: a value,
fake.answers["agents.state"] = ({ channel }) => ({ status: "running" }); // or fn(args) -> it (thrown: refused)
await runThePanel(galaxia);
fake.made("notices.send"); // [{title, text, ...}]: each call's args, in order
fake.calls; // [{call, args}]: every call, as the definition names it
fake.refused; // [{call, kind, message}]: what the platform would have refused
```

### Calls are checked as the platform checks them

Each call goes through the protocol's capability check, which the protocol's test vectors pin just as they pin the
server's. It checks the manifest's capabilities, the agents attached, the call's arguments and their types, and that
the system tier is refused to an app that is not first party. A refused call rejects with a `GalaxiaError` of its kind
(`refused`, `invalid` or `not_found`), as it would in a real panel.

### Options

| Option | Meaning |
|---|---|
| `manifest` | The app's `app.toml` as data (`name`, `label`, `capabilities`, `events`). Left out, the fake plays one of Galaxia's own apps, first party, asking for every system capability. With `null`, every call is allowed, but its arguments are still checked. |
| `firstParty` | Whether the app comes with Galaxia, which the system tier needs. |
| `instance` | The instance its panel shows (`galaxia.instance`: app, label, group `"g"`, id `"i1"`, ...). With `null`, there is none. |
| `attached` | The channels of the agents attached to it. `agents.attach` and `agents.detach` change `fake.attached`. |
| `calls` | The calls served, as the platform's hello lists them (for `galaxia.has`). Any other call is refused as not served here (`not_found`). By default, every public call a panel makes, plus the system tier's calls for the system capabilities it asks for, if it is first party. |
| `answers` | Each call's answer, by its name in the definition. You can also set `fake.answers[...] = ...` as the test goes. |

### Default answers

Where the test gives no answer, the fake answers:

| Call | Default answer |
|---|---|
| `agents.attached` | The agents attached. |
| `agents.state` | An idle agent. |
| `events.insert` | Keeps the rows in `fake.rows`, which `events.read` and `events.subscribe` give back, so `galaxia.events.on` works. |
| `notices.send` | An id. |
| `settings.get` | `fake.settings`. |
| `config.look` (system tier) | The look as asked, or else `"system"`, `"acting"`. |
| `notify.leave` (system tier) | `"default"`. |
| any other call | What its definition says it answers, empty: `null`, `{}`, `[]`, `""`, `0` or `false`. |

`galaxia.request(path)` rejects unless `fake.answers.request` answers it, as `fn({path, body, options})`.

### Streams

The test pushes into streams. Each stream that a call opens is kept, with its arguments recorded. The example uses
`agents.terminal`, a system-tier stream:

```ts
const s = galaxia.system.agents.terminal("c1", 80, 24, { open: true }); // as the panel opens it
fake.stream("agents.terminal").args; // {channel: "c1", cols: 80, rows: 24, open: true}: the newest open
fake.push("agents.terminal", { data: bytes, at: 3, reset: true }); // an item to each open stream of the call
fake.stream("agents.terminal").end(failure("gone", "...")); // ended by Galaxia's side (failed, or not)
fake.streams("agents.terminal")[0].closed; // true once either side ended it
fake.onStream("agents.view", (s) => s.push(view)); // each as it opens
```

A stream's answer (`answers[call]`) is its first item, or `fn(args, stream)`, which pushes the items itself. As
Galaxia's page does, `ui.theme`, `ui.selection`, `ui.mode` and the system tier's `layout.watch` give the current value
first.

### Handlers

The fake drives the handlers a panel registers, as Galaxia calls them:

| Method | What it does |
|---|---|
| `fake.tool(name, args, caller)` | Calls a tool the panel answers, and gives its result, `{content, isError}`. |
| `fake.intent(kind, data)` | Sends an intent. |
| `fake.link(form, values, part)` | Opens one of the app's links. |
| `fake.noticeOpened(where, id)` | Reports that a notice was opened. |
| `fake.setSettings(values)` | Keeps the settings, and tells `settings.onChange`. |
| `fake.dropOn(item, x, y)` | (1.4) Drops something on the panel, and gives its `ui.onDrop` handler's answer: whether it took it. |

`galaxia.ui.followPress` is the kit's own, and works as it is, on the panel's window's pointer events.
`fake.released()` (1.4) is Galaxia's page saying that the button went up where the frame never heard it, which ends
every press the panel follows.

### The connection

The fake's connection can go as it does when the platform restarts. `fake.drop()` ends each open stream as `"gone"`
and fails every call the same way. `fake.reopen()` opens the connection again, and whatever waits for that is told:
`events.on`, for example, subscribes again from its place. This is how to test a panel's reconnecting.

## Panel lint

`python -m galaxia.testing.lint_panels`, run in the app's folder (or with `--app FOLDER` for another), lints the app's
panel with ESLint's recommended rules:

- its `panel/index.html`'s scripts, which share one scope;
- its ES modules, each import checked against what the module it names exports, including the panel kit's, as this
  Galaxia serves them.

It runs Node on `lint_panels.mjs`, which loads ESLint from the app's own `node_modules`. Add `eslint`, `@eslint/js` and
`globals` as dev dependencies, at the versions Galaxia's frontend has.

A library whose panel code the app's backend serves (such as galaxia-fileedit's, at `/api/fileedit/`) is followed where
it is installed. Pass `--served URL=FOLDER` to check its modules for what the panel imports of them:

```sh
python -m galaxia.testing.lint_panels --served "/api/fileedit/=$(python -c 'import galaxia_fileedit; print(galaxia_fileedit.PANEL)')"
```

In the library's own repository, `--modules FOLDER` lints its modules themselves, each as an ES module of a page with
the panel kit.

## Browser tests with Playwright

Galaxia serves its test home for Playwright, with the app installed, the server in a process of its own as above:

```sh
python -m galaxia.testing.serve --app . --port 47931
```

The home has a group `demo`, a Claude Code actor that the list shows as "Parser fixes", and a Codex actor shown by its
last request. They are stored at a fixed time, and the platform's clock is an hour after (`AT` and `NOW` in the
helpers). The apps' processes keep that clock too (`GALAXIA_CLOCK_BEHIND`, and `galaxia_app`'s `held_clock`), so every
run draws the same page.

### Setting up

Galaxia's Playwright helpers come with it. `python -m galaxia.testing.e2e_path --link e2e/galaxia` makes `e2e/galaxia`
a link to them, whichever Galaxia is installed. They load Playwright from the app's own `node_modules`. Set up the app's
repository in these steps.

**Step 1: `package.json`.** Add `@playwright/test` as a dev dependency, at the version in Galaxia's
`frontend/compositor/package.json`. Then run `npm install` and `npx playwright install chromium firefox webkit`.

**Step 2: `playwright.config.ts`.** Link the helpers as the config loads, and start the platform as its `webServer`:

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

**`test.ts`.** Its `test` fails a test whose page threw, and closes the apps a test opened after it. It also has:

- `appOrigin`, `appFrame`, `closePanel`, `panelMenu`, `attachTo`, `fakePanelSocket`, `caretAt` and `modKey`;
- `skipIn` and `fixmeIn`, for a test that can't run in an engine, or a bug known there;
- `oneProcess`, called at the top of a spec file, which runs its tests in a Chrome that keeps every frame in the page's
  process. This is for tests whose own pointer crosses from one frame to another (a row of the Sidebar hovered, then
  its card), which Playwright's pointer doesn't do across Chrome's processes when one of them is an app;
- `desktopApp`, the desktop app played in the page, for a panel's native pages: where the page asks for them to be
  kept, a still picture sent, and those drawn;
- `holdCalls`, which holds the calls a panel makes over its own connection. Calls that would message or start an actor
  (the test home's actors have no terminal to type into) are answered by the test, or refused with
  `throw new Refusal("busy", ...)`. The platform's answers to other calls can be changed on their way back.

```ts
const held = await holdCalls(page, { "agents.send": (args) => ({ channel: args.channel }) });   // before it opens
// ... the panel sends ...
expect(held.map((c) => c.args.text)).toEqual(["hello"]);
```

**The page's own connection.** The page's WebSocket, `/_galaxia/ws`, carries the system tier's calls, which the
compositor makes. It is routed through the test once for a page, from its start (`connection.ts`'s `pageRouted`, which
`test` sets up before the test runs and `fakePanelSocket` adds to as well, since two routes of one WebSocket don't
combine). So a helper called once the page is open uses the connection the page has open:

- `pageHomeAs` makes the home the page follows (`home.watch`) and reads now (`home.read`) as the test makes it. With
  `{ still: true }` the home is held still from its first read, as a load reads it, and the platform's changes aren't
  handed on.
- `opensAs` handles the page's opens of an app's instance (`apps.open`): each is answered by the test, passed on with
  arguments of the test's own, or passed on as it came.
- `appsListedAs` changes the page's lists of the apps found and of a group's instances (`apps.list`) on their way back.
- For any other call, use `pageRouted(page)`'s `calls`, `changes` and `replies`.

The page reads no route of its own for these (`/api/home`, `/api/stream`, `/api/apps`), so a test fakes the calls,
not those routes.

```ts
await opensAs(page, (args, go) => {
  if (args.app !== "files" || args.folder) return false;               // passed on as it came
  go.pass({ ...args, folder: repo });                                  // passed on with a folder of the test's
  return true;
});
```

**`home.ts`** has the home's actors, `open` and `openActor`.

**`app-panels.ts`** has `alone` (an app opened with no agent of its own) and `pickTheme` (the page's theme picked as
the user picks it, in Settings, which is Galaxia's own app).

**`tree.ts`** fakes the list's tree: the home's `nodes` (folders, tasks, and groups placed, titled or hidden) and its
`items` (the node that each actor, by its channel, and each app window, as `app:<instance id>`, is under).

- Its builders change a home, or a group's `apps.list` answer, in place: `inTask` (a task and what is in it),
  `inFolder` (a folder and what is filed in it), `withGroup` (a group's place, title and hidden mark) and `withNodes`
  (any nodes and items).
- `treeAs` puts the tree where the page reads it, before the page opens. The page reads the tree from the home it
  follows and from each group's `apps.list`, and keeps whichever was read later (by its `now`), so `treeAs` changes
  both.
- `treeNow` gives the tree as a change of it answers (`nodes`, `items`, `now`), for a test that answers a `tree.*` call
  itself.

```ts
import { appItem, inTask, treeAs } from "./galaxia/tree";
await treeAs(page, (tree) => inTask(tree, 99, [channel, appItem(instance)]));   // the two one task
```

## Continuous integration

An app repository's CI workflow (as in Galaxia's own apps, such as Notes and the Browser) checks Galaxia out beside the
app, at `../galaxia`, and sets it up before the app's own steps. It needs Python 3.11 or newer, and Node 22 with
corepack enabled (for pnpm):

```sh
pip install -e ../galaxia                    # Galaxia from its checkout; no extras are needed
(cd ../galaxia && node build.mjs)            # builds the platform, its page, the panel kit and the shipped apps
                                             # (the workspace's packages installed from its lockfile first): what tests serve
pip install -e .
pnpm install --frozen-lockfile
pnpm exec playwright install --with-deps chromium firefox webkit
```

Then it runs the checks on this page: the Python tests, the conformance check, the panel lint
(`python -m galaxia.testing.lint_panels`) and the browser tests (`GALAXIA_PYTHON=python pnpm e2e`).

Galaxia installed from its repository's URL, as a wheel, already has the build in it: its `setup.py` runs `build.mjs`
as the wheel is made, where Node and pnpm are available. Galaxia runs the Notepad example's browser tests the same
way.

## What the harness doesn't cover

An app that reaches the outside world, such as a web API, fakes it in its own tests. Its backend runs in a process of
its own, so it reads where its fake is from its environment, which the platform passes on. Slack's backend, for
example, reads a fake Slack client from `SLACK_FAKE=<a .py file or module>:<class>`, and Paper news reads a file of
arXiv's pages from `PAPER_NEWS_ARXIV`. Each app's `playwright.config.ts` sets its own variables before the platform
starts.
