---
title: Inside Galaxia
outline: 3
---

An app can also run inside Galaxia. Installed, its program becomes the app's **backend**, which Galaxia starts and keeps
running. With a **panel**, the app shows a page of its own in Galaxia's page, in a task, beside the agents'
conversations. Both are written as [Outside Galaxia](writing-an-app.md) describes, with the same manifest, calls and
handlers. This page covers only what each adds or changes.

## The backend

Installed in Galaxia, an app's program is its **backend**: Galaxia starts it and keeps it running.

### What changes

| | Outside Galaxia | Installed in Galaxia |
|---|---|---|
| Starting it | You start it. | Galaxia starts it with the manifest's `[backend] command` when it is first needed, and again if it stops. |
| Its manifest | Given to `connect()`. | `app.toml` in the app's folder, with a `[backend]`. |
| `connect()` | Names the manifest and group, or reads them from the environment. | Takes no arguments. |
| What it prints | Its own. | Goes to the app's log. See [What it prints](#what-it-prints). |
| Its dependencies | Whatever environment you run it in. | Listed in its package, and installed in an environment of its own when the app is installed. See [Packaging a Python backend](#packaging-a-python-backend). |
| Its capabilities | Declared in the manifest it connects with. | Shown to the user, who approves them, before the app is installed. |

An installed backend also gets what [What Galaxia does for it](#what-galaxia-does-for-it) lists.

### Its command

The manifest names the command that runs the backend:

```toml
[backend]
command = ["python", "-m", "notepad.backend"]    # a Python backend, run in the app's folder
# command = ["node", "dist/backend.mjs"]         # a TypeScript backend, built into one file
```

A first `"python"` is the Python of the app's own environment, or else Galaxia's. The backend calls `connect()` with
no arguments, since Galaxia started it. Galaxia's test app Notepad
(`tests/apps/notepad/`) has a Python backend, and Memo (`tests/apps/memo/`) is the same backend in TypeScript:

<div class="langs" markdown>

```python
# notepad/backend.py
import os

from galaxia_app import connect


def setup(galaxia):                                 # a test calls it with FakeGalaxia's object
    @galaxia.instances.on_open                      # a new instance: its title
    def opened(here, args):
        return {"title": os.path.basename(here.instance.folder or "") or "Notepad"}

    @galaxia.tools.handle("add")                    # here = galaxia.at(the instance the call is on)
    def add(here, args, caller):
        here.events.insert([{"type": "notepad.added", "payload": {"text": args["text"]},
                             "properties": {"by": caller.channel or "user"}}])
        here.panels.tell({"said": f"kept: {args['text']}"})    # to every open panel of the instance
        return f"kept: {args['text']}"

    @galaxia.agents.on_attached
    def attached(here, channel):
        here.agents.tell("The notepad holds: ...", channel=channel)    # into that agent's context


if __name__ == "__main__":
    galaxia = connect()                             # no arguments: Galaxia started it
    setup(galaxia)
    galaxia.run()                                   # served until Galaxia closes the connection
    # what follows run() is the program's cleanup
```

```ts
// src/backend.ts
import path from "node:path";
import type { Galaxia } from "@galaxia/app";

export function setup(galaxia: Galaxia): void {
  // a test calls it with FakeGalaxia's object
  galaxia.instances.onOpen((here) => ({ title: path.basename(here.instance.folder || "") || "Memo" }));

  galaxia.tools.handle("add", async (here, args, caller) => {
    // here = galaxia.at(the instance the call is on)
    await here.events.insert([
      { type: "memo.added", payload: { text: args.text }, properties: { by: caller.channel || "user" } },
    ]);
    await here.panels.tell({ said: `kept: ${args.text}` }); // to every open panel of the instance
    return `kept: ${args.text}`;
  });

  galaxia.agents.onAttached(async (here, channel) => {
    await here.agents.tell("The memo holds: ...", { channel }); // into that agent's context
  });
}

// src/main.ts: what the manifest's command runs, once built
import { connect } from "@galaxia/app";
import { setup } from "./backend.ts";

const galaxia = await connect(); // no arguments: Galaxia started it
setup(galaxia);
await galaxia.run(); // served until Galaxia closes the connection
// what follows run() is the program's cleanup
```

</div>

### How it runs

- **Started when needed:** Galaxia starts the backend when something first needs it, such as an agent calling one of
  its tools, and restarts it if it dies. Whatever the app keeps (Notepad keeps its open panels and its settings),
  `setup` keeps, in its closure or wherever it likes.
- **Ending:** when Galaxia closes the connection, `galaxia.run()` returns. In TypeScript, then let go of whatever keeps
  the process alive, such as a server or an interval (`unref()` a timer that shouldn't keep it alive); otherwise Galaxia
  ends the process 5 seconds later.
- **Reattached:** when Galaxia holds a backend through a supervisor, it may attach the backend again in the middle of a
  session, after the stream to it dropped. The SDK handles this itself (see [Reattaching](app-protocol.md#reattaching)
  in the app protocol): each call that is waiting fails with `Gone`, each stream ends, and the app's handlers and state
  carry on as they were.

### What it prints

Import the SDK before anything that prints. In a backend that Galaxia started, anything printed after the import (by
your code, a library or a child process) goes to the app's log, `<home>/apps/<name>/log`.

The backend's child processes inherit neither the connection nor Galaxia's mark (`GALAXIA_APP`), so a child process
that imports the SDK is not an app: its `connect()` fails with a `GalaxiaError` of kind `not_started`.

### What Galaxia does for it
- **Its schedules:** Galaxia runs the app's `[[schedules]]`. See [Schedules](#schedules).
- **Its files:** `Response.file_at(path, media_type, filename, download=False)` (in TypeScript,
  `Response.fileAt(path, { mediaType, filename, download, root })`) answers a request with a file on disk that Galaxia
  serves itself, with ranges, so a video can seek and a large PDF loads in parts. Galaxia serves only a regular file under the app's data folder, the instance's folder or
  the app's own folder (with capability `docs`, also under a `root` that it names). Anything else is refused with 403.
- **Its own processes:** with capability `processes`, Galaxia starts the backend as a client of its machine's
  supervisor, and the backend can run processes of its own there, which keep running while the backend restarts.
  Galaxia's Executor app runs agents' background commands this way.
- **Its capabilities:** the user approves them when the app is installed, and the Apps page shows them.

### Schedules
An installed app can have Galaxia run work for it at set times, such as fetching a feed each morning. Galaxia calls
the backend's `schedules.on` handler when a schedule is due, starting the backend first if it isn't running. Each
schedule is declared in the manifest:

```toml
[[schedules]]
name = "digest"
at = "08:30"                      # a time of day, or a list of them; or every = "30m"
days = ["mon", "wed", "fri"]      # none: every day
timezone = "America/Los_Angeles"  # none: the computer's
catch_up = true                   # a run missed while Galaxia was off or the computer asleep: run once on waking
```

| Key | Meaning |
|---|---|
| `name` | The schedule's name, which its handler is registered for. |
| `at` | A time of day, `HH:MM` on a 24-hour clock, or a list of them. |
| `every` | Instead of `at`: `90s`, `30m` or `6h`, one minute at least, counted from midnight of each day it runs (`6h` is 00:00, 06:00, 12:00 and 18:00). |
| `days` | The days it runs, as the first three letters of each day's name. None: every day. |
| `timezone` | An IANA time zone's name. None: the computer's. |
| `catch_up` | Whether a run missed while Galaxia was off, or the computer asleep, is run once on waking. By default, true. |

The handler is given the time the run was due, and returns the seconds until it should be tried again, or nothing when
it is done:

<div class="langs" markdown>

```python
@galaxia.schedules.on("digest")
def digest(due):
    if not send_digest():
        return 600                     # try again in 10 minutes
```

```ts
galaxia.schedules.on("digest", async (due) => {
  if (!(await sendDigest())) return 600; // try again in 10 minutes
});
```

</div>

A schedule's name is given once, `every` is one minute at least, and `timezone` must be a time zone, or the manifest is
refused. A unit test runs one with `FakeGalaxia`'s `scheduled(name, due)`.

### Packaging a Python backend

Lay the backend out as a Python package (`notepad/`), with a `pyproject.toml` that names the project, and a manifest
command that names the module (`python -m notepad.backend`). Its modules then import by their package's name, both in
its process and in its tests.

List the backend's dependencies in `pyproject.toml`, under `[project] dependencies`; a `requirements.txt` works too.
Leave `galaxia_app` out, because Galaxia gives each app its own copy.

When the app is installed, an app with dependencies gets its own environment, at `<folder>/.venv`, with `galaxia_app`,
`galaxia_interface` and the app's dependencies in it. An app laid out as a package has its folder installed in that
environment too, as `pip install -e .` would. An app with no dependencies runs on Galaxia's own Python.

### Packaging a TypeScript backend

A TypeScript backend runs as one built file. Its build bundles the program and everything it imports, `@galaxia/app`
and any other dependency, into one ES module for Node, and the manifest's command runs that file on the Node found on
the PATH (version 22 or newer). Memo's `build.mjs` is a dozen lines of rolldown, and any bundler that targets Node will
do.

So installing a TypeScript app installs nothing for it: no `npm install`, no install scripts and no network access. The
installed folder holds everything the backend runs on. Its `node_modules`, if it has any, are left behind, because they
belong to its build, so the app's repository, or its release, keeps the built file. A dependency that can't be bundled,
such as a native addon, is not supported yet.

### Installing

- **While developing,** add the folder that holds the app to `GALAXIA_APPS_PATH`, and restart Galaxia.
- **To install** the app, run `galaxia apps install <folder | git URL>`, or use the Apps page in Settings. Either one
  shows what the app may do and asks first, then copies the app to `<home>/apps/<name>`, where `<home>` is Galaxia's
  home, `~/.galaxia`.

Galaxia comes with only its own apps, in its `apps/` folder. Its index lists the apps that the Apps page in Settings
offers. `galaxia apps install <name>` installs one of them by its name, and a new home installs those marked `default`
from git on its first run. Each app in the index is a repository of its own, set up as
[Testing an app](testing-an-app.md) describes, with its tests, its CI against Galaxia, and its panel's lint.

### Testing the backend
Besides the unit tests that [Outside Galaxia](writing-an-app.md#testing) describes, an installed backend can be checked
as Galaxia runs it:

- **The conformance check** runs the backend's command and checks that it speaks the protocol:

<div class="langs" markdown>

```sh
python -m galaxia_app.conformance --app . -- python -m notepad.backend
```

```sh
python -m galaxia_app.conformance --app . -- node dist/backend.mjs
```

</div>

- **Against a real Galaxia,** `galaxia.testing` runs the command in the app's manifest on a home of the test's own.
  [Testing an app](testing-an-app.md) describes it.

## The panel

A panel shows an app in Galaxia's own page: a web page in a frame, in a task, beside the agents' conversations. The user
works in it, and so do the app's agents, through its tools. This part covers what an app with a panel specifies, on the
panel's side and on its program's side.

An app installed in Galaxia can have a panel, and so can (1.9) one outside Galaxia. For an app outside Galaxia, Galaxia
asks the program for the panel's files, since it may be on another machine, and the SDK answers with the files of the
panel's folder. Here, "the page" means Galaxia's page, which holds the panels.

### The panel's manifest keys
| Key | Meaning |
|---|---|
| `[panel] entry` | The panel's page, a file of the app's folder. |
| `[panel] compact` | (1.3) When minimized, the panel draws a small form of its own. See [Minimized](#minimized). |
| `[panel] popups` | (1.3) The names of the popups that the panel opens. See [Popups](#popups). |
| `[panel] slot` | (1.4) Where the panel draws. `"panel"`, the default, is a panel of a task. The other slots are the screen's own places, for [Galaxia's own apps](galaxias-own-apps.md) alone. |
| `[[tools]]` with `handled_by = "panel"` | A tool that the panel answers, from what it shows. See [Tools the panel answers](#tools-the-panel-answers). |
| `[[handles]]` | An intent the app takes, for the given `types`, such as `intent = "open-file"` for `types = ["text/markdown"]`: a Markdown file asked for opens in this app's panel. See [Intents, links and notices](#intents-links-and-notices). |
| `[[links]]` | The forms of `ag://<app>/<path>` link that open the panel there. See [Intents, links and notices](#intents-links-and-notices). |

Galaxia's test app Notepad (`tests/apps/notepad/`) has a panel:

```toml
[panel]
entry = "panel/index.html"
compact = true                    # (1.3) a small form of its own when minimized
popups = ["notes"]                # (1.3) the popups its panel opens

[[tools]]
name = "picked"                   # answered by its panel, not its backend
description = "The note the user has picked in the notepad, if any."
handled_by = "panel"

[[handles]]                       # an intent it takes: a Markdown file asked for opens here
intent = "open-file"
types = ["text/markdown"]

[[links]]                         # ag://notepad/note/3 opens the panel at that note
form = "note/<n>"
about = "A note: its number, the first 1."
```

### Connecting
The panel is a page on the app's own origin. It connects with the panel kit:

```html
<link rel="stylesheet" href="/_galaxia/kit.css">    <!-- the theme's colours, for a panel that uses them -->
<script src="/_galaxia/kit.js"></script>
<script src="/_galaxia/galaxia.js"></script>
<script>
(async () => {
  const galaxia = await Galaxia.connect();             // bound to the instance the panel shows: galaxia.instance
  galaxia.events.on(["notepad.added"], draw);          // each one so far, then each as it comes; again after a restart
  galaxia.tools.handle("picked", () => picked || "the user has picked no note");
  galaxia.ui.onMessage((m) => show(m));                // what the backend's panels.tell sends
  galaxia.intents.on("open-file", (d) => open(d.path));
  galaxia.links.onOpen((form, values, part) => goTo(values.n));
  galaxia.settings.onChange((s) => remindAfter(s.remind_after));
  await galaxia.events.insert([{ type: "notepad.added", payload: { text }, properties: { by: "user" } }]);
  await galaxia.agents.tell(`added a note: ${text}`, { author: "the user" });
})();
</script>
```

### The panel's galaxia object

The panel's object has the program's calls under the same names, in camelCase (`docs.clearZone`), with their optional
parameters in one object after the required ones. Some calls are the program's alone, such as `panels.tell` and
`data.folder`. These are the panel's own:

- `galaxia.request(path, body?, { method, query, keepalive })`, `galaxia.stream(path, query?)` and
  `galaxia.url(path, query?)` reach the app's program. See [Asking the program](#asking-the-program).
- `galaxia.events.on(types, fn, { channel, after })` follows events, keeping its place, and subscribes again whenever
  the panel's connection opens again (after Galaxia restarted, for example). It returns `{ close(), position }`.
- `galaxia.agents.tell(text, { channel, source, author, timestamp, id })` works as the program's does.
- `galaxia.has(name)` says whether this Galaxia serves a call here, named as the object has it (`"ui.nativePlace"`) or
  as the definition does (`"ui.native_place"`).
- `galaxia.settings.get()` and `galaxia.settings.onChange(fn)`.
- `galaxia.origin` is Galaxia's own origin, where what the page shows is served, such as an actor's avatar
  (`/avatars/<name>.svg`) or an app's mark (`/apps/mark/<app>.svg`).
- The page's own calls are under `galaxia.ui`:
    - `selection` (the agent in focus), `theme` and `actors`, each a stream that starts with the current value. `actors`
      gives the group's actors as Galaxia's list shows them, and needs capability `actors`.
    - `focus` (an attached agent's message box focused), `show` (an actor's Chat shown; needs capability
      `message_actors`), `intent`, `link` and `close`.
    - `requestFocus`, which asks the page to focus the panel's frame, since Firefox won't let a frame's own script take
      focus.
    - `spellingCheck` and `spellingLearn`, where the desktop app has spelling.
    - (1.3) `mode`, `compactHeight`, `setMode` and `popup`; (1.4) `drag`, `onDrop` and `followPress`. Each is described
      below.

A call returns a promise, which is rejected with an `Error` that carries the refusal's `kind`, or after the page has
waited 30 seconds. A stream supports `for await`, `.on(fn)` and `.close()`.

### The program's side
The app's program answers its panel's own requests with routes, and is told as its panels open and close.

<div class="langs" markdown>

```python
from galaxia_app import Invalid

@galaxia.requests.get("notes/<n>")             # "<name>" a segment; "<rest...>" the rest of the path
def note(here, query, n):                      # GET: data is the query
    return {"n": int(n)}                       # sent as JSON

@galaxia.requests.post("remind")               # POST, PUT, ...: data is the JSON body
def remind(here, body, request):               # a `request` parameter: the Request too (query, panel, raw body)
    after = float(body.get("after", 5))
    if after < 0:
        raise Invalid("after: seconds")        # 400 {"error": "invalid", "message": "after: seconds"}
    return {"in": after}

@galaxia.requests.post("image", raw=True)      # the body's bytes as they came: a picture, a file
def image(here, data):
    return keep(data)
```

```ts
import { Invalid } from "@galaxia/app";

galaxia.requests.get("notes/<n>", (here, query, { n }) => ({ n: Number(n) })); // "<name>" a segment; "<rest...>" the rest
galaxia.requests.post("remind", (here, body: { after?: number }, values, request) => {
  // POST, PUT, ...: data is the JSON body; request: the Request (query, panel, raw body)
  const after = body.after ?? 5;
  if (after < 0) throw new Invalid("after: seconds"); // 400 {"error": "invalid", "message": "after: seconds"}
  return { in: after };
});
galaxia.requests.post("image", (here, data: Uint8Array) => keep(data), { raw: true }); // the body's bytes as they came
```

</div>

- **Paths:** in a route's path, `<name>` matches one segment and `<rest...>` matches the rest of the path. In Python the
  values come as keyword arguments, and in TypeScript as one object.
- **Data:** for a GET, the route's data is the query. For POST, PUT and the other methods, it is the JSON body. A body
  that is not JSON is refused with 400 before the route runs, unless the route is `raw`: a raw route is given the
  body's bytes as they came.
- **The request:** in Python a parameter named `request` is given the `Request`, and in TypeScript it is the fourth
  argument. It has the query, the panel's id and the raw body.
- **Anything else:** `requests.route(method, path)` takes another method, and `requests.handle(fn)` takes any request
  that no route takes, as `fn(here, request)`.

A route returns JSON or a `Response`. A raised error answers with its status, as `{"error": kind, "message": ...}`:

| Raised | Status |
|---|---|
| `Invalid` | 400 |
| `Refused` | 403 |
| `NotFound` | 404 |
| `Busy` | 409 |
| any other `GalaxiaError` | 500 |

### Answers that are not JSON

| Answer | What it is |
|---|---|
| `Response.file_at(...)` | A file on disk. For an installed app, Galaxia serves it itself, with ranges (see [What Galaxia does for it](#what-galaxia-does-for-it)); for an app outside Galaxia, it is sent as its bytes. |
| `Response.stream(items)` | A stream of frames, each `(head, data)`: a JSON object and either bytes or nothing, or a head alone. The panel reads them with `galaxia.stream` over its own connection to Galaxia, so no HTTP connection is held for the stream. This matters because a browser keeps only six connections to an origin. |
| `Response.events(items)` | Server-sent events, each `(name, value)`. |
| `Response.chunks(items)` | A body, piece by piece. |

TypeScript also has `Response.json(value, status)`, `Response.text(text)` and `Response.error(kind, message)`. A stream
of frames, as the program serves it:

<div class="langs" markdown>

```python
from galaxia_app import Response

@galaxia.requests.get("frames")
def frames(here, query):
    return Response.stream(({"n": i}, render(i)) for i in range(10))
```

```ts
import { Response } from "@galaxia/app";

galaxia.requests.get("frames", () =>
  Response.stream(Array.from({ length: 10 }, (_, i) => [{ n: i }, render(i)])), // any iterable, or async iterable
);
```

</div>

### Panels opening and closing

`panels.on_open` and `panels.on_close` tell the program as each panel of an instance connects and goes away: closed,
reloaded, or its page left. Each is called as `fn(here, panel)`. The panel's id comes with its requests
(`request.panel`) and its tool calls (`caller.panel`), so a program can keep track of what each panel has open, and
forget it when the panel goes.

`here.panels.tell(message)` sends a message to every open panel of the instance, which a panel takes with
`galaxia.ui.onMessage`, and `here.panels.count()` says how many are open.

### Asking the program
The panel asks its program with `galaxia.request`, which names its instance and its panel, and gives back the JSON:

```js
const { notes } = await galaxia.request("count");
await galaxia.request("remind", { after: 5 });                   // a body: POST (or { method: "PUT" })
await galaxia.request("image", file);                            // a Blob, ArrayBuffer or typed array: its bytes
await galaxia.request("remind", { after: -1 }).catch((e) => e.kind);   // "invalid"; e.message, e.status
for await (const { head, data } of galaxia.stream("frames")) draw(head.n, data);   // data: a Uint8Array, or null
```

`keepalive` lets a last request outlive the page, such as a save as the panel closes.

What the panel's page loads by itself, such as an `<img src>`, a download link or a video, can't go through
`galaxia.request`. `galaxia.url(path, query?)` gives the URL of the program's `path` for the panel's own instance:

```js
img.src = galaxia.url(`file/${encodeURIComponent(name)}`);       // its route "file/<name>"
link.href = galaxia.url("export", { dl: 1 });                    // a query of its own, by name
```

Such a request names no panel. Some pages that the program serves need their own relative URLs to resolve under their
instance, such as a file shown in a frame with its images beside it. Serve such a page at
`/api/w/<group>/<instance>/<path>` instead; it reaches the same route.

### Tools the panel answers
A tool with `handled_by = "panel"` is answered from what the panel shows, such as the note the user has picked:

```js
galaxia.tools.handle("picked", (args, caller) => picked || "the user has picked no note");
```

The handler returns text, `{content, isError}`, or a promise of either. A tool call that reaches a panel with no handler
for it fails at once.

### Intents, links and notices
Three handlers open the panel at something:

- **Intents,** for the manifest's `[[handles]]`: `galaxia.intents.on(kind, fn)` is called with what is asked for, such
  as `{path}` for `open-file`. A panel asks for one itself with `galaxia.ui.intent(...)`, and whichever app handles it
  opens.
- **Links,** for the manifest's `[[links]]`: `galaxia.links.onOpen(fn)` is called as `fn(form, values, part)` when a
  link of one of the app's forms is clicked, as in `ag://notepad/note/3#milk`. The panel is shown first, then told.
  `galaxia.ui.link(href)` opens any app's link.
- **Notices:** `galaxia.notices.onOpen(fn)` is called as `fn(where, id)` when the user clicks one of the instance's
  notifications.

A call to one of these that comes before the panel has registered its handler is held until it has, as when a click on
a link opened the panel.

### The panel library
The panel library is part of the contract. Galaxia serves it on every app's origin, versioned with the protocol:

| Path | What it is |
|---|---|
| `/_galaxia/galaxia.js` | The panel kit: `Galaxia.connect()`. Its types are in `/_galaxia/galaxia.d.ts`, generated from the definition. |
| `/_galaxia/kit.js` | `agKit`: `el(tag, attrs, ...kids)`, `ago(t)` and `patch(box, kids)`. Its types are in `/_galaxia/kit.d.ts`. |
| `/_galaxia/kit.css` | Galaxia's theme colours (`var(--ink)`, `var(--surface)`, ...), light and dark, and a terminal's too: `--term-bg`, `--term-ink`, its 16 colours (`--ansi-black` to `--ansi-bright-white`) and its selection (`--ansi-selection`). |

These files come from the `@galaxia/kit` package, in Galaxia's own workspace, which also has a `FakeGalaxia` for a
panel's unit tests (see [Panel unit tests](testing-an-app.md#panel-unit-tests)).

Any other library, such as a Markdown renderer, a sanitizer or an editor, is the app's own. Bundle it in the panel's
folder, or have the program serve it, as galaxia-fileedit does.

Esc, and keys with Ctrl or ⌘ that the panel leaves unhandled, go on to the page, as they would outside the frame. The
page draws a × over the panel's top right corner, so a bar along the panel's top should keep `var(--ag-corner)` clear
at its right end.

### Minimized
Galaxia minimizes an app's panel as it minimizes an agent's pane, by the same rules:

- with the panel's own button, beside its ×;
- by dragging the bar above or below it past its minimum size;
- panels side by side are always minimized together;
- a panel is never minimized where nothing whole would be left above or below it to take the room.

(1.3) The panel is told its mode: first the current mode, then each change.

```js
galaxia.ui.mode((mode) => document.body.classList.toggle("compact", mode === "compact"));   // "whole" | "compact"
```

- **With a small form of its own** (`[panel] compact = true`), the panel stays drawn when minimized, as tall as it asks.
  Say the height as the small form's content changes: `galaxia.ui.compactHeight(px)` returns the height it is given,
  clamped by the page to between 28 and 240. The page draws the way back and the panel's × to the right of the small
  form. Notepad's small form shows how many notes it has, and the latest two.
- **Without a small form**, the page shows a one-line bar in the panel's place: the app's mark (or else its initial),
  its name, and how many of its instance's notices are open. The panel's frame is kept as it is, out of sight, so
  pressing the bar shows it whole again at once, with its state and scroll as they were.
- `galaxia.ui.setMode("whole" | "compact")` asks for either mode, as the panel's button would. The layout's rules still
  apply, and it returns the mode the panel has now.
- Where the panel can be minimized, the page draws its minimize button beside the ×, and the corner the panel keeps
  clear, `var(--ag-corner)`, grows to cover both: 72px, or 40px with the × alone. The kit sets it as the page says.

### Popups
(1.3) A popup is the app's own page again, in a second frame: the same entry, on its own origin, so one bundle serves
both. The page places it outside the panel, over everything else, as a hover card or a drop-down. Name each popup in
the manifest (`[panel] popups = ["notes"]`) and open it from the panel:

```js
const card = await galaxia.ui.popup("notes", {
  anchor: { x, y, w, h },        // in the panel's own coordinates (none: the whole panel)
  place: "below",                // or "above"; the other side where that has more room
  width: [220, 320],             // a number, or [least, most]: as wide as the most, within the window
  height: [48, 420],             // as tall as the popup's page within these and the room
  close: "hover",                // besides Esc and a press away: once the pointer is off it and its anchor a moment
});
card.post({ notes });            // to the popup, over a MessagePort of their own (the page relays nothing)
card.onMessage((m) => pick(m.pick));
card.onPlace(({ side, w, h }) => {});   // placed, and again as it moves
card.onClose((why) => {});              // "esc" | "away" | "hover" | "closed" | "gone"
card.close();
```

In the popup's own page, `Galaxia.connect()` resolves once the page has opened it, with `galaxia.popup` set. In a
panel, `galaxia.popup` is `null`.

```js
const galaxia = await Galaxia.connect();
if (galaxia.popup) {                                   // its name, and the panel that opened it at the other end
  galaxia.popup.onMessage((m) => draw(m.notes));       // those that came first are held for the first listener
  list.onclick = (i) => galaxia.popup.post({ pick: i });
}
```

- While a panel of the app is open, the page keeps a frame of the app's popup page loaded and waiting, so a popup opens
  at once. Keep the popup's page light, and draw from what the panel sends.
- A popup is as tall as its body, margins included, within the range asked. Let its body grow with its content.
- One popup is open at a time. Opening another closes it, and so does its panel being minimized, closed or hidden.
- A popup has the page's `ui` calls that act on the page (`focus`, `show`, `intent`, `link` and the theme) and its
  program's requests (`galaxia.request`, `stream` and `url`). It has no connection of its own, so it is never one of
  the instance's panels. For anything else, it asks the panel that opened it.
- In the desktop app, a popup is shown over a native page (the Browser's) only once that page is out of sight under its
  still picture.

### Dragging
(1.4) `galaxia.ui.drag(item, x, y)`, called while a press is held (on its `pointerdown`, or a move after it), drags
`item` out of the panel. The page draws the item's label under the pointer, and the call resolves with where it went:
`{dropped: true, on: "page" | <app>}`, or `{dropped: false}`. An item is `{kind, label?, ...}`, with these kinds:

| `kind` | Its fields |
|---|---|
| `actor` | `channel`, `group` |
| `file` | `path` |
| `link` | `href` |
| `text` | `text` |
| `<app>.<what>` | the app's own |

`galaxia.ui.onDrop((item, x, y) => took)` takes what is dropped on the panel, and returns whether it took it. A drop can
be another panel's drag, or the page's own, such as an actor's row in the list. A panel with no `onDrop` handler is no
place to drop. The page itself takes an actor (it shows it), and a link or a file (it opens them, as a click would).

For a drag inside the panel, such as a bar or a row picked up, follow the press with
`galaxia.ui.followPress(el, ev, { move, end })`. It calls `end` once however the press ends: released, or lost, as
when the pointer is let go over a native page of the desktop app, where the frame never hears it.

### Native views
In the desktop app, a panel can keep a native web page over part of itself. This needs capability `native_view`; the
Browser shows its tabs this way.

- `galaxia.ui.nativePlace({target, x, y, w, h, covered})` says where the page goes, in the panel's coordinates, as it
  moves (each frame). `covered` is true while something of the panel's own is over it. `nativePlace(null)` places none,
  and `galaxia.has("ui.nativePlace")` says whether the panel can.
- While something covers the page, the desktop app sends a still picture of it (`galaxia.ui.nativeStills`, with items
  `{target, url}`). The panel draws the picture where the page is, under whatever covers it, and then says so with
  `galaxia.ui.nativeDrawn(target)`. The page is then hidden.
- The program gets the desktop app's link to the pages with its `native.on_link` handler, `fn(link)`: their DevTools
  protocol, both ways.

### An editor of the shared files
An app that shows a folder's files and edits them with the user and its agents doesn't need to write its own editor.
[galaxia-fileedit](https://github.com/galaxia-hq/galaxia-fileedit) is one: a library of its own, not part of Galaxia,
built on Galaxia's shared files (`docs`), the edit guard (`edit_guard`) and files that Galaxia serves
(`Response.file_at`).

Its backend, `galaxia_fileedit.FileEdit(galaxia, ...)`, is made in the app's `setup` and registers its handlers on the
`galaxia` object: its panel's requests (`edit/...`), its agents' file tools, the guard on their own edit tools, and its
mode. It serves its panel's code from the app's own origin, through its route `fileedit/...`.

An app depends on galaxia-fileedit at a pinned version, as a git URL with a tag in its `pyproject.toml` dependencies,
and its panel imports its modules from there. Galaxia's Files app and its LaTeX editor are built on it, and its README
explains how to use it.

### Testing the panel
A panel's code is unit-tested with the panel kit's `FakeGalaxia`, and the panel itself in a browser with Playwright;
[Testing an app](testing-an-app.md) describes both. Its program's routes are tested with the program's `FakeGalaxia`
(`fake.request(inst, "GET", "count")`, with `panel=` to ask as a panel would), as
[Outside Galaxia](writing-an-app.md#testing) describes.
