---
title: Apps inside Galaxia
outline: 3
---

An app can also run inside Galaxia. Once installed, its program becomes the app's **backend**, which Galaxia starts and
keeps running. With a **panel**, the app shows its own web page in Galaxia, in a task, beside the agents'
conversations. Both use the manifest, calls and handlers that [Standalone apps with Galaxia agents](standalone-apps.md) describes. This page
covers only what each adds or changes.

## The backend

### What changes

Compared with a [standalone app](standalone-apps.md), an installed app's backend differs in these ways:

| | Standalone | Installed in Galaxia |
|---|---|---|
| Starting it | You start it. | Galaxia runs the manifest's `[backend] command` when the backend is first needed, such as when an agent calls one of its tools, and restarts it if it stops. |
| Its manifest | Given to `connect()`. | `app.toml` in the app's folder, with a `[backend]` table. |
| `connect()` | Names the manifest and group, or reads them from the environment. | Takes no arguments. |
| What it prints | Its own. | Goes to the app's log. See [What it prints](#what-it-prints). |
| Its dependencies | Whatever environment you run it in. | Installed with the app. See [Packaging a Python backend](#packaging-a-python-backend) and [Packaging a TypeScript backend](#packaging-a-typescript-backend). |
| Its capabilities | Declared in the manifest it connects with. | Approved by the user before the app is installed. |

Galaxia also does more for an installed backend: see [What Galaxia does for it](#what-galaxia-does-for-it).

### Its command

The manifest's `[backend]` table names the command that runs the backend, in the app's folder:

```toml
[backend]
command = ["python", "-m", "notepad.backend"]    # a Python backend
# command = ["node", "dist/backend.mjs"]         # a TypeScript backend, built into one file
```

A leading `"python"` runs the Python of the app's own environment, or Galaxia's if the app has none. Here is the
backend of Galaxia's test app Notepad (`tests/apps/notepad/`), cut down, and the same backend in TypeScript from Memo
(`tests/apps/memo/`):

<div class="langs" markdown>

```python
# notepad/backend.py
from galaxia_app import connect


def setup(galaxia):                         # a test calls it with FakeGalaxia's object
    @galaxia.tools.handle("add")
    def add(here, args, caller):
        here.events.insert([{"type": "notepad.added", "payload": {"text": args["text"]},
                             "properties": {"by": caller.channel or "user"}}])
        return f"kept: {args['text']}"


if __name__ == "__main__":
    galaxia = connect()                     # no arguments: Galaxia started it
    setup(galaxia)
    galaxia.run()                           # returns when Galaxia closes the connection
    # clean up here
```

```ts
// src/backend.ts
import type { Galaxia } from "@galaxia/app";

export function setup(galaxia: Galaxia): void {
  // a test calls it with FakeGalaxia's object
  galaxia.tools.handle("add", async (here, args, caller) => {
    await here.events.insert([
      { type: "memo.added", payload: { text: args.text }, properties: { by: caller.channel || "user" } },
    ]);
    return `kept: ${args.text}`;
  });
}

// src/main.ts: what the manifest's command runs, once built
import { connect } from "@galaxia/app";
import { setup } from "./backend.ts";

const galaxia = await connect(); // no arguments: Galaxia started it
setup(galaxia);
await galaxia.run(); // returns when Galaxia closes the connection
// clean up here
```

</div>

### How it runs

- **Ending:** when Galaxia closes the connection, `galaxia.run()` returns. A TypeScript backend should then release
  whatever keeps Node running, such as a server or an interval (`unref()` a timer that shouldn't keep it alive).
  Otherwise Galaxia ends the process 5 seconds later.
- **Reattaching:** the backend keeps running while Galaxia itself restarts, and Galaxia then attaches to it again
  instead of starting a new one. Calls that were waiting fail with `Gone` and streams end, but the backend's handlers
  and state are kept. The SDK handles this for you; see [Reattaching](app-protocol.md#reattaching) in the app protocol.

### What it prints

Import the SDK before anything that prints. Anything printed after the import, by your code, a library or a child
process, goes to the app's log, `<home>/apps/<name>/log`.

### What Galaxia does for it

- **Schedules:** Galaxia runs the app's `[[schedules]]`. See [Schedules](#schedules).
- **Files on disk:** `Response.file_at(path, media_type, filename, download=False)` (in TypeScript,
  `Response.fileAt(path, { mediaType, filename, download, root })`) answers a request with a file that Galaxia serves
  itself, with ranges, so a video can seek and a large PDF loads in parts. Galaxia serves only a regular file under the
  app's data folder, the instance's folder or the app's own folder, or, with capability `docs`, under a `root` the app
  names. Anything else is refused with 403.
- **Processes of its own:** with capability `processes`, the backend can run processes under its machine's supervisor,
  which keep running while the backend restarts. Galaxia's Executor app runs agents' background commands this way.

### Schedules

An installed app can have Galaxia run work at set times, such as fetching a feed each morning. When a schedule is due,
Galaxia calls the backend's `schedules.on` handler, starting the backend first if it isn't running. Declare each
schedule in the manifest:

```toml
[[schedules]]
name = "digest"
at = "08:30"
days = ["mon", "wed", "fri"]
timezone = "America/Los_Angeles"
catch_up = true
```

| Key | Meaning |
|---|---|
| `name` | The schedule's name, which its handler is registered for. |
| `at` | A time of day, `HH:MM` on a 24-hour clock, or a list of them. |
| `every` | Instead of `at`: an interval such as `90s`, `30m` or `6h`, at least one minute, counted from midnight of each day it runs (`6h` runs at 00:00, 06:00, 12:00 and 18:00). |
| `days` | The days it runs, each as the first three letters of its name. None: every day. |
| `timezone` | An IANA time zone name. None: the computer's. |
| `catch_up` | Whether a run missed while Galaxia was off or the computer was asleep runs once on waking. By default, true. |

The handler gets the time the run was due. It returns the number of seconds after which to try again, or nothing when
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

Galaxia refuses a manifest that gives a schedule's name twice, an `every` under one minute, or an unknown time zone. A
unit test runs a schedule with `FakeGalaxia`'s `scheduled(name, due)`.

### Packaging a Python backend

Lay the backend out as a Python package (`notepad/`) with a `pyproject.toml` that names the project, and have the
manifest's command run the module (`python -m notepad.backend`). Its modules then import by the package's name, both in
its process and in its tests.

List the backend's dependencies in `pyproject.toml` under `[project] dependencies`, or in a `requirements.txt`. Leave
out `galaxia_app`: Galaxia gives each app its own copy.

When an app with dependencies is installed, it gets its own environment at `<folder>/.venv`, with `galaxia_app`,
`galaxia_interface` and the app's dependencies. An app laid out as a package is also installed in that environment, as
`pip install -e .` would. An app with no dependencies runs on Galaxia's own Python.

### Packaging a TypeScript backend

A TypeScript backend runs as one built file. Its build bundles the program and everything it imports, `@galaxia/app`
included, into one ES module for Node. The manifest's command runs that file on the Node found on the PATH (version 22
or newer). Memo's `build.mjs` is a dozen lines of rolldown, and any bundler that targets Node will do.

Installing a TypeScript app installs nothing for it: no `npm install`, no install scripts and no network access.
Installing doesn't copy `node_modules`, so keep the built file in the app's repository or its release. A dependency
that can't be bundled, such as a native addon, isn't supported.

### Installing

- **While developing,** add the folder that holds the app to `GALAXIA_APPS_PATH` and restart Galaxia.
- **To install** the app, run `galaxia apps install <folder | git URL>` or use the Apps page in Settings. Either one
  shows what the app may do and asks first, then copies the app to `<home>/apps/<name>`, where `<home>` is Galaxia's
  home (by default `~/.galaxia`).

Galaxia ships only its own apps, such as Chat, the Sidebar and Settings. Other apps, such as Files and Notes, are listed
in Galaxia's app index. The Apps page offers them, `galaxia apps install <name>` installs one by name, and a new home
installs those marked `default` from git on its first run. Each is a repository of its own, with its tests, its CI
against Galaxia and its panel's lint, set up as [Testing an app](testing-an-app.md) describes.

### Testing the backend

Besides the [unit tests](standalone-apps.md#testing) every app has, you can check the backend as Galaxia runs it:

- **The conformance check** runs the backend's command and checks that it speaks the protocol:

<div class="langs" markdown>

```sh
python -m galaxia_app.conformance --app . -- python -m notepad.backend
```

```sh
python -m galaxia_app.conformance --app . -- node dist/backend.mjs
```

</div>

- **Against a real Galaxia,** `galaxia.testing` runs the manifest's command on a test home of its own.

[Testing an app](testing-an-app.md) describes both.

## The panel

A panel is the app's own web page, shown in a frame in a task, beside the agents' conversations. The user works in it,
and the app's agents work in it through its tools. On this page, "the page" means Galaxia's page, which holds the
panels.

A standalone app can have a panel too. Galaxia asks its program for the panel's files, and the SDK answers with
the files of the panel's folder.

### The panel's manifest keys

| Key | Meaning |
|---|---|
| `[panel] entry` | The panel's page, a file in the app's folder. |
| `[panel] compact` | When minimized, the panel draws a small form of its own. See [Minimized](#minimized). |
| `[panel] popups` | The names of the popups the panel opens. See [Popups](#popups). |
| `[panel] slot` | Where the panel draws. The default, `"panel"`, is a panel in a task. The other slots are the screen's own places, for [Galaxia's own apps](galaxias-own-apps.md) only. |
| `[[tools]]` with `handled_by = "panel"` | A tool that the panel answers. See [Tools the panel answers](#tools-the-panel-answers). |
| `[[handles]]` | An intent the app takes for the given `types`. With `intent = "open-file"` and `types = ["text/markdown"]`, Markdown files open in this app's panel. See [Intents, links and notices](#intents-links-and-notices). |
| `[[links]]` | The forms of `ag://<app>/<path>` link that open the panel there. See [Intents, links and notices](#intents-links-and-notices). |

Notepad's:

```toml
[panel]
entry = "panel/index.html"
compact = true
popups = ["notes"]

[[tools]]
name = "picked"                   # answered by the panel
description = "The note the user has picked in the notepad, if any."
handled_by = "panel"

[[handles]]                       # Markdown files open here
intent = "open-file"
types = ["text/markdown"]

[[links]]                         # ag://notepad/note/3 opens the panel at note 3
form = "note/<n>"
about = "A note: its number, the first 1."
```

### Connecting

The panel is a page on the app's own origin. It connects with the panel kit:

```html
<link rel="stylesheet" href="/_galaxia/kit.css">    <!-- the theme's colors -->
<script src="/_galaxia/kit.js"></script>
<script src="/_galaxia/galaxia.js"></script>
<script>
(async () => {
  const galaxia = await Galaxia.connect();             // bound to the panel's instance: galaxia.instance
  galaxia.events.on(["notepad.added"], draw);          // past events first, then each new one
  galaxia.tools.handle("picked", () => picked || "the user has picked no note");
  galaxia.ui.onMessage((m) => show(m));                // what the program's panels.tell sends
  galaxia.intents.on("open-file", (d) => open(d.path));
  galaxia.links.onOpen((form, values, part) => goTo(values.n));
  galaxia.settings.onChange((s) => remindAfter(s.remind_after));
  await galaxia.events.insert([{ type: "notepad.added", payload: { text }, properties: { by: "user" } }]);
  await galaxia.agents.tell(`added a note: ${text}`, { author: "the user" });
})();
</script>
```

### The panel's galaxia object

The panel's `galaxia` object has the program's calls under the same names, in camelCase (`docs.clearZone`), with
optional parameters in one object after the required ones. A few calls belong to the program alone, such as
`panels.tell` and `data.folder`. The panel also has calls of its own:

- `galaxia.request(path, body?, { method, query, keepalive })`, `galaxia.stream(path, query?)` and
  `galaxia.url(path, query?)` reach the app's program. See [Asking the program](#asking-the-program).
- `galaxia.events.on(types, fn, { channel, after })` follows events. It keeps its place and subscribes again whenever
  the panel reconnects, as after Galaxia restarts. It returns `{ close(), position }`.
- `galaxia.has(name)` says whether a call is available here. Use it for the desktop app's calls, such as
  `ui.nativePlace` and `ui.spellingCheck`. Name the call in camelCase or as the definition does (`ui.native_place`).
- `galaxia.origin` is Galaxia's own origin. Load Galaxia's images from it, such as an actor's avatar
  (`/avatars/<name>.svg`) or an app's mark (`/apps/mark/<app>.svg`).
- The page's own calls are under `galaxia.ui`:
    - `selection` (the agent in focus), `theme` and `actors` are streams that start with the current value. `actors`
      lists the group's actors as Galaxia's list shows them, and needs capability `actors`.
    - `focus` focuses an attached agent's message box. `show` shows an actor's Chat, and needs capability
      `message_actors`. `close` closes the panel. `intent` and `link` are described in
      [Intents, links and notices](#intents-links-and-notices).
    - `requestFocus` asks the page to focus the panel's frame, since Firefox doesn't let a frame's own script take
      focus.
    - `spellingCheck` and `spellingLearn` check spelling in the desktop app.
    - `mode`, `compactHeight` and `setMode` (see [Minimized](#minimized)), `popup` (see [Popups](#popups)), and `drag`,
      `onDrop` and `followPress` (see [Dragging](#dragging)).

A call returns a promise. It is rejected with an `Error` carrying the refusal's `kind`, or after 30 seconds without an
answer. A stream supports `for await`, `.on(fn)` and `.close()`.

### The program's side

The program answers its panel's requests with routes, and is told as its panels open and close.

<div class="langs" markdown>

```python
from galaxia_app import Invalid

@galaxia.requests.get("notes/<n>")
def note(here, query, n):                      # GET: the data is the query
    return {"n": int(n)}                       # sent as JSON

@galaxia.requests.post("remind")
def remind(here, body, request):               # POST: the data is the JSON body
    after = float(body.get("after", 5))
    if after < 0:
        raise Invalid("after: seconds")        # 400 {"error": "invalid", "message": "after: seconds"}
    return {"in": after}

@galaxia.requests.post("image", raw=True)
def image(here, data):                         # the body's bytes
    return keep(data)
```

```ts
import { Invalid } from "@galaxia/app";

galaxia.requests.get("notes/<n>", (here, query, { n }) => ({ n: Number(n) })); // GET: the data is the query
galaxia.requests.post("remind", (here, body: { after?: number }, values, request) => {
  // POST: the data is the JSON body
  const after = body.after ?? 5;
  if (after < 0) throw new Invalid("after: seconds"); // 400 {"error": "invalid", "message": "after: seconds"}
  return { in: after };
});
galaxia.requests.post("image", (here, data: Uint8Array) => keep(data), { raw: true }); // the body's bytes
```

</div>

- **Paths:** `<name>` matches one segment and `<rest...>` matches the rest of the path. Python passes the values as
  keyword arguments, and TypeScript as one object.
- **Data:** a GET route gets the query. Routes for other methods get the JSON body. A body that isn't JSON is refused
  with 400 before the route runs, unless the route is `raw`, which gets the body's bytes as they came.
- **The request:** in Python, a parameter named `request` gets the `Request`; in TypeScript it is the fourth argument.
  It has the query, the panel's id and the raw body.
- **Other methods:** `requests.route(method, path)` takes any other method, and `requests.handle(fn)` takes any request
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
| `Response.file_at(...)` | A file on disk. For an installed app, Galaxia serves it, with ranges (see [What Galaxia does for it](#what-galaxia-does-for-it)). For a standalone app, the SDK sends the file's bytes. |
| `Response.stream(items)` | A stream of frames. Each frame is `(head, data)`, a JSON object and bytes or nothing, or a head alone. The panel reads it with `galaxia.stream` over its own connection to Galaxia, so the stream doesn't hold one of the six HTTP connections a browser allows per origin. |
| `Response.events(items)` | Server-sent events, each `(name, value)`. |
| `Response.chunks(items)` | A body, piece by piece. |

TypeScript also has `Response.json(value, status)`, `Response.text(text)` and `Response.error(kind, message)`. Serving
a stream of frames:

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

`panels.on_open` and `panels.on_close` are called as `fn(here, panel)` when a panel of the instance connects, and when
it goes away: closed, reloaded, or navigated away. A panel's requests carry its id in `request.panel`, and its tool
calls in `caller.panel`, so the program can track what each panel has open and forget it when the panel goes.

`here.panels.tell(message)` sends a message to every open panel of the instance, which receives it with
`galaxia.ui.onMessage`. `here.panels.count()` says how many panels are open.

### Asking the program

The panel asks its program with `galaxia.request`, which names the panel and its instance, and returns the JSON answer:

```js
const { notes } = await galaxia.request("count");
await galaxia.request("remind", { after: 5 });                   // a body: POST (or { method: "PUT" })
await galaxia.request("image", file);                            // a Blob, ArrayBuffer or typed array: its bytes
await galaxia.request("remind", { after: -1 }).catch((e) => e.kind);   // "invalid"; e.message, e.status
for await (const { head, data } of galaxia.stream("frames")) draw(head.n, data);   // data: a Uint8Array, or null
```

`keepalive` lets a last request outlive the page, such as a save as the panel closes.

What the panel's page loads by itself, such as an `<img src>`, a download link or a video, can't use
`galaxia.request`. `galaxia.url(path, query?)` gives the URL of the program's `path` for the panel's instance:

```js
img.src = galaxia.url(`file/${encodeURIComponent(name)}`);       // the route "file/<name>"
link.href = galaxia.url("export", { dl: 1 });                    // with a query
```

A request made this way names no panel. If a page the program serves needs its relative URLs to resolve under its
instance, such as a file shown in a frame with its images beside it, serve it at `/api/w/<group>/<instance>/<path>`
instead. That reaches the same route.

### Tools the panel answers

A tool with `handled_by = "panel"` is answered from what the panel shows, such as the note the user has picked:

```js
galaxia.tools.handle("picked", (args, caller) => picked || "the user has picked no note");
```

The handler returns text, `{content, isError}`, or a promise of either. A call to a tool that the panel has no handler
for fails at once.

### Intents, links and notices

Three handlers open the panel at something:

- **Intents,** for the manifest's `[[handles]]`: `galaxia.intents.on(kind, fn)` is called with what is asked for, such
  as `{path}` for `open-file`. To ask for one, call `galaxia.ui.intent(...)`, and the app that handles it opens.
- **Links,** for the manifest's `[[links]]`: when the user clicks a link of one of the app's forms, such as
  `ag://notepad/note/3#milk`, the panel is shown, then `galaxia.links.onOpen(fn)` is called as `fn(form, values, part)`.
  `galaxia.ui.link(href)` opens any app's link.
- **Notices:** `galaxia.notices.onOpen(fn)` is called as `fn(where, id)` when the user clicks one of the instance's
  notifications.

A call that arrives before the panel has registered its handler waits until it has, as when clicking a link opened the
panel.

### The panel library

Galaxia serves the panel library on every app's origin. It is part of the protocol and versioned with it:

| Path | What it is |
|---|---|
| `/_galaxia/galaxia.js` | The panel kit: `Galaxia.connect()`. Its types are in `/_galaxia/galaxia.d.ts`. |
| `/_galaxia/kit.js` | `agKit`: `el(tag, attrs, ...kids)`, `ago(t)` and `patch(box, kids)`. Its types are in `/_galaxia/kit.d.ts`. |
| `/_galaxia/kit.css` | Galaxia's theme colors (`var(--ink)`, `var(--surface)`, ...), light and dark, and a terminal's: `--term-bg`, `--term-ink`, its 16 colors (`--ansi-black` to `--ansi-bright-white`) and its selection (`--ansi-selection`). |

These files come from the `@galaxia/kit` package in Galaxia's workspace, which also has a `FakeGalaxia` for a panel's
unit tests (see [Panel unit tests](testing-an-app.md#panel-unit-tests)).

Any other library, such as a Markdown renderer, a sanitizer or an editor, is the app's own. Bundle it in the panel's
folder, or have the program serve it, as galaxia-fileedit does.

Esc, and keys with Ctrl or ⌘ that the panel doesn't handle, go on to Galaxia's page. The page draws a × over the
panel's top right corner, and a minimize button beside it where the panel can be minimized. A bar along the panel's top
should keep `var(--ag-corner)` clear at its right end: the kit sets it to 72px with both buttons, or 40px with the ×
alone.

### Minimized

The user can minimize a panel as they can an agent's pane: with the panel's minimize button, or by dragging the bar
beside it past its minimum size. Panels side by side are minimized together.

The panel is told its mode, first the current one and then each change:

```js
galaxia.ui.mode((mode) => document.body.classList.toggle("compact", mode === "compact"));   // "whole" | "compact"
```

- **With a small form** (`[panel] compact = true`), the panel stays drawn when minimized, at the height it asks for.
  Call `galaxia.ui.compactHeight(px)` as the small form's content changes. It returns the height given, between 28 and
  240. The page draws the restore button and the × to the right of the small form. Notepad's small form shows how many
  notes it has, and the latest two.
- **Without a small form,** the page shows a one-line bar in the panel's place: the app's mark (or its initial), its
  name, and how many of the instance's notices are open. The panel's frame is kept out of sight, so it comes back at
  once, with its state and scroll position.
- `galaxia.ui.setMode("whole" | "compact")` asks for either mode, as the panel's button would. The layout's rules still
  apply, and it returns the mode the panel now has.

### Popups

A popup is the app's own page again in a second frame: the same entry, on its own origin, so one bundle serves both.
The page places it outside the panel, over everything else, as a hover card or a drop-down. Name each popup in the
manifest (`[panel] popups = ["notes"]`) and open it from the panel:

```js
const card = await galaxia.ui.popup("notes", {
  anchor: { x, y, w, h },        // in the panel's coordinates; none: the whole panel
  place: "below",                // or "above"; the other side if it has more room
  width: [220, 320],             // a number, or [least, most]: the most that fits the window
  height: [48, 420],             // the popup page's height, within these and the room
  close: "hover",                // besides Esc and a click away: once the pointer leaves it and its anchor
});
card.post({ notes });            // to the popup, over a MessagePort of their own
card.onMessage((m) => pick(m.pick));
card.onPlace(({ side, w, h }) => {});   // placed, and again as it moves
card.onClose((why) => {});              // "esc" | "away" | "hover" | "closed" | "gone"
card.close();
```

In the popup's own page, `Galaxia.connect()` resolves once the page has opened it, with `galaxia.popup` set. In a
panel, `galaxia.popup` is `null`.

```js
const galaxia = await Galaxia.connect();
if (galaxia.popup) {                                   // its name; its other end is the panel that opened it
  galaxia.popup.onMessage((m) => draw(m.notes));       // messages sent earlier are held for the first listener
  list.onclick = (i) => galaxia.popup.post({ pick: i });
}
```

- While a panel of the app is open, the page keeps the app's popup page loaded in a waiting frame, so a popup opens at
  once. Keep the popup's page light, and draw from what the panel sends.
- A popup is as tall as its body, margins included, within the range asked for. Let its body grow with its content.
- One popup is open at a time. Opening another closes it, and so does its panel being minimized, closed or hidden.
- A popup has the page's `ui` calls (`focus`, `show`, `intent`, `link` and the theme) and its program's requests
  (`galaxia.request`, `stream` and `url`). It has no connection of its own, so it is never one of the instance's
  panels. For anything else, it asks the panel that opened it.
- In the desktop app, a popup over a native page, such as the Browser's, shows once that page has been replaced by its
  still picture (see [Native views](#native-views)).

### Dragging

`galaxia.ui.drag(item, x, y)`, called while a press is held (on `pointerdown`, or a move after it), drags `item` out of
the panel. The page draws the item's label under the pointer, and the call resolves with where it went:
`{dropped: true, on: "page" | <app>}`, or `{dropped: false}`. An item is `{kind, label?, ...}`:

| `kind` | Its fields |
|---|---|
| `actor` | `channel`, `group` |
| `file` | `path` |
| `link` | `href` |
| `text` | `text` |
| `<app>.<what>` | the app's own |

`galaxia.ui.onDrop((item, x, y) => took)` takes what is dropped on the panel, and returns whether it took it. A drop can
come from another panel's drag or from the page, such as an actor's row in the list. Nothing can be dropped on a panel
with no `onDrop` handler. The page itself takes an actor (it shows it), and a link or a file (it opens it, as a click
would).

For a drag inside the panel, such as moving a bar or a row, follow the press with
`galaxia.ui.followPress(el, ev, { move, end })`. It calls `end` once however the press ends, including when the press
is lost, as when the pointer is released over a native page of the desktop app, where the frame never hears it.

### Native views

In the desktop app, a panel can keep a native web page over part of itself. This needs capability `native_view`. The
Browser shows its tabs this way.

- `galaxia.ui.nativePlace({target, x, y, w, h, covered})` says where the page goes, in the panel's coordinates. Call it
  each frame while the page moves. Set `covered` while something of the panel's own is over it. `nativePlace(null)`
  places no page. `galaxia.has("ui.nativePlace")` says whether the panel can place one.
- While something covers the page, the desktop app sends a still picture of it (`galaxia.ui.nativeStills`, with items
  `{target, url}`). The panel draws the picture where the page is, under whatever covers it, then calls
  `galaxia.ui.nativeDrawn(target)`, and the page is hidden.
- The program's `native.on_link` handler, `fn(link)`, gets the desktop app's two-way link to the pages' DevTools
  protocol.

### An editor of the shared files

An app that shows a folder's files and edits them with the user and its agents can use
[galaxia-fileedit](https://github.com/galaxia-hq/galaxia-fileedit) instead of its own editor. It is a separate library,
not part of Galaxia, built on Galaxia's shared files (`docs`), the edit guard (`edit_guard`) and files that Galaxia
serves (`Response.file_at`).

Its backend, `galaxia_fileedit.FileEdit(galaxia, ...)`, is created in the app's `setup` and registers its handlers on
the `galaxia` object: its panel's requests (`edit/...`), its agents' file tools, the guard on their own edit tools, and
its mode. It serves its panel's code from the app's own origin, through its route `fileedit/...`.

Depend on galaxia-fileedit at a pinned version, as a git URL with a tag in `pyproject.toml`'s dependencies. The panel
imports its modules from there. Galaxia's Files app and LaTeX editor are built on it, and its README explains how to use
it.

### Testing the panel

Test the panel's code with the panel kit's `FakeGalaxia`, and the panel itself in a browser with Playwright, as
[Testing an app](testing-an-app.md) describes. Test the program's routes with the program's `FakeGalaxia`
(`fake.request(inst, "GET", "count")`, with `panel=` to ask as a panel would), as
[Testing](standalone-apps.md#testing) in the main guide describes.
