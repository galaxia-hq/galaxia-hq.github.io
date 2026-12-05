---
title: Writing an app
---

This guide shows how to write a Galaxia app with the Python SDK: its manifest, its backend and its panel, and how to
test, package and install it. It is for developers who have Galaxia installed and want to build an app of their own.

## What an app is

An app is a folder with three parts:

- a **manifest**, `app.toml`, which says what the app is and what it may do;
- a **backend**, which runs as a program of its own;
- a **panel**, a web page that Galaxia shows beside an agent's conversation.

The backend talks to Galaxia through the `galaxia_app` library, over the backend's standard input and output. The
panel talks to Galaxia through the panel kit, over a WebSocket on the app's own port. Both use the same `galaxia`
object, at protocol version 1.4.

That object is defined once, as data, by Galaxia's app interface: the definition of every call, the wire format, the
manifest's format, the capability rules, and test vectors for them. [The app protocol](app-protocol.md) is its
specification. In Python the interface is read by the `galaxia_interface` package, and `galaxia_app` is built on it. An
app imports only `galaxia_app`.

The two packages together are the Python SDK. You can install it on its own from a checkout of Galaxia with
`pip install galaxia/sdk`, and it is also installed with Galaxia itself.

Features marked (1.3) or (1.4) on this page came in that version of the protocol. See [Versions](#versions) for how
to use a feature newer than the version your app asks for.

### The example: Notepad

The example throughout this guide is Notepad, Galaxia's test app, in `tests/apps/notepad/` in Galaxia's repository.
It is a notepad that the user and their agents share. To start an app, copy its layout:

```text
notepad/
  app.toml                the manifest
  pyproject.toml          the backend as a Python package: its name, its dependencies
  notepad/__init__.py
  notepad/backend.py      the backend: setup(galaxia), and the program that runs it
  panel/index.html        the panel
  tests/test_notepad.py   its unit tests (FakeGalaxia)
  e2e/                    its browser tests, with package.json, playwright.config.ts, tsconfig.json
```

See [Testing](#testing) for the unit tests and the browser tests.

### Backends in TypeScript

You can also write the backend in TypeScript, with the `@galaxia/app` package. It works the same way: `connect()`,
the same `galaxia` object (typed from the definition), the same handlers, and a `FakeGalaxia` for its tests. It runs
on Node as one built file (`command = ["node", "dist/backend.mjs"]`). Its test app is Memo, in `tests/apps/memo/`,
which is Notepad's backend ported to TypeScript. [TypeScript backends](typescript-backends.md) covers it, following
this guide's examples. The rest of this page is about the Python SDK.

## The manifest

Notepad's `app.toml`:

```toml
name = "notepad"
label = "Notepad"
version = "1"
description = "a notepad you and your agents share"
instances = "per-folder"          # one | per-folder | per-checkout | per-repository | many
access = "task"                   # task | group
galaxia = "1.3"                   # the protocol version it needs
instructions = """What its agents are told: Notepad is a notepad the user sees beside your conversation..."""

[backend]
command = ["python", "-m", "notepad.backend"]    # run in the app's folder

[panel]
entry = "panel/index.html"
compact = true                    # (1.3) a small form of its own when minimized
popups = ["notes"]                # (1.3) the popups its panel opens

[[tools]]                         # a tool agents call: notepad_add
name = "add"
description = "Keep a note in the user's notepad."
input_schema = { type = "object", properties = { text = { type = "string" } }, required = ["text"] }

[[tools]]
name = "picked"                   # answered by its panel, not its backend
description = "The note the user has picked in the notepad, if any."
handled_by = "panel"

[[events]]                        # its own event type in the group's log
name = "notepad.added"
properties = ["by"]

[[handles]]                       # an intent it takes: a Markdown file asked for opens here
intent = "open-file"
types = ["text/markdown"]

[[links]]                         # ag://notepad/note/3 opens the panel at that note
form = "note/<n>"
about = "A note: its number, the first 1."

[[settings]]                      # what the user sets for it on the Apps page
name = "remind_after"
label = "Remind me after"
type = "choice"                   # string | path | boolean | choice (with `choices`)
choices = ["5", "30", "60"]
default = "5"
description = "Seconds before its Remind me button rings."

[[settings]]
name = "tell_agents"
label = "Tell agents what I add"
type = "boolean"
default = true

[capabilities]
notify = true                     # notifications to the user
context = true                    # what it says is put in its agents' context
```

### Top-level keys

| Key | Meaning |
|---|---|
| `name` | The app's name, in lower case letters, digits and `_`. Its tools are named `notepad_<tool>` and its events `notepad.<what>`. |
| `label` | The name the user sees. |
| `version` | The app's version. |
| `description` | What the app is, in a few words. |
| `instances` | Which instances the app has: `one`, `per-folder`, `per-checkout`, `per-repository` or `many`. |
| `access` | Who may use an instance: `"task"` for the agents in its task, or `"group"` for every agent in the group. |
| `galaxia` | The protocol version the app needs. An older Galaxia refuses to install it, and says why. |
| `instructions` | What the app's agents are told about it. |
| `[backend] command` | The command that runs the backend. It runs in the app's folder, and `"python"` is the Python of the app's environment. |
| `[panel] entry` | The panel's page. |
| `[panel] compact` | (1.3) When minimized, the panel draws a small form of its own. See [Minimized](#minimized). |
| `[panel] popups` | (1.3) The names of the popups its panel opens. See [Popups](#popups). |

### Entries

| Entry | Meaning |
|---|---|
| `[[tools]]` | A tool that agents call, named `<app>_<name>` (here `notepad_add`), with a `description` and an `input_schema`. With `handled_by = "panel"`, the panel answers it instead of the backend. |
| `[[events]]` | An event type of the app's own in the group's log, with its `properties`. |
| `[[handles]]` | An intent the app takes, for the given `types`. Here, a Markdown file that is asked for opens in Notepad. |
| `[[links]]` | A form of link that an agent can write, such as `ag://notepad/note/3`, which opens the panel there. `about` says what the link means. |
| `[[settings]]` | Something the user sets for the app on the Apps page: its `name`, `label`, `type` (`string`, `path`, `boolean`, or `choice` with `choices`), `default` and `description`. See [Settings](#settings). |
| `[capabilities]` | What the app may do beyond its own events, tools and panel. Notepad asks for `notify` (notifications to the user) and `context` (what it says is put in its agents' context). See [Capabilities](#capabilities). |

### More keys

Other apps use more keys. Galaxia's test apps Scribe and Shelf (`tests/apps/scribe/` and `tests/apps/shelf/` in
Galaxia's repository) show each of them.

| Key | Meaning |
|---|---|
| `[agent] offered = true` | The app starts an agent of its own. The menu lists it as "Notepad…", and `galaxia actors new --notepad` starts one. |
| `mark = "mark.svg"` | The app's icon, shown on that agent's avatar. |
| `[[schedules]]` | Work the backend does on its own, at set times. |
| `replaces = ["old"]` | The app takes over the instances of an app that is gone. |
| `folded = "..."` | What the merge of two groups says the app does with the merged group's instance. |
| `from_config = "<section>.<key>"` (in a setting) | A key of the home's `config.toml` whose value the setting takes the first time, when the user has never set one. An app that moves a setting out of `config.toml` keeps the user's value this way. |

The keys for contributions (`[[commands]]`, `[[menus]]`, `[[badges]]` and `[[status]]`) are described in
[Contributions](#contributions).

## The backend

The backend is a plain program. It connects, registers what it answers on the `galaxia` object, and runs:

```python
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
        return f"kept: {args['text']}"              # text, JSON, a ToolResult, or ToolResult.error(...)

    @galaxia.agents.on_attached
    def attached(here, channel):
        here.agents.tell("The notepad holds: ...", channel=channel)    # into that agent's context

    @galaxia.requests.get("count")                  # its panel's galaxia.request("count")
    def count(here, query):
        return {"notes": len(here.events.read(["notepad.added"]))}


if __name__ == "__main__":
    galaxia = connect()                             # the hello; every later connect() gives the same object
    setup(galaxia)
    galaxia.run()                                   # served until the platform closes the connection
    # what follows run() is the program's cleanup
```

### How it runs

The manifest's command, `python -m notepad.backend`, runs the backend in the app's folder. The platform starts it when
it is first needed and restarts it if it dies.

A call to a handler that arrives before `galaxia.run()` waits for it, so everything `setup` registers is in place
first. Each handler runs in a thread of its own, and every call is safe from any thread. Whatever the app keeps
(Notepad keeps its open panels and its settings), `setup` keeps, in its closure or wherever it likes.

When the platform holds a backend through a supervisor, it may attach the backend again in the middle of a session,
after the stream to it dropped. The library handles the platform's reattach hello itself (see
[Reattaching](app-protocol.md#reattaching) in the app protocol): each call that is waiting raises `Gone`, each stream ends, and the app's handlers
and state carry on as they were. The library's first hello says that it accepts a reattach (`"reattach": true`).

### Standard output belongs to the protocol

Import `galaxia_app` before anything that prints. In a process that the platform started, the import takes stdin and
stdout for the protocol, so any later `print` (yours, a library's or a child process's) goes to the app's log,
`<home>/apps/notepad/log`.

The backend's child processes inherit neither the connection nor the platform's mark, so a child process that imports
`galaxia_app` is not an app: its `connect()` raises `GalaxiaError` with kind `not_started`. Test your backend with
`FakeGalaxia` (see [Testing](#testing)).

### Apps Galaxia did not start

An app doesn't have to be installed in Galaxia. The same program, run by you (a script, a desktop app, a program on
another machine), connects to the Galaxia it finds and works as an installed app does: agents get its tools, its
instance opens in the platform, and it can message agents. So any app you build can use Galaxia's agents, with the
context of everything else the user does in Galaxia, without running agents or managing their context itself.

```python
from galaxia_app import connect

galaxia = connect()                      # its app.toml from the folder it runs in; the Galaxia of ~/.galaxia
galaxia = connect(url="http://127.0.0.1:4200", manifest="path/to/app.toml", group="research")
```

For a whole example, see [Messenger](https://github.com/galaxia-hq/Galaxia/tree/main/examples/messenger), in
Galaxia's repository: a messaging app with its own page, where you write to your agents and they answer. Its README
says how to run it.

- **Where Galaxia is:** `url`, else `GALAXIA_URL`, else the home's `run/address.json` (in `$GALAXIA_HOME`, else
  `~/.galaxia`).
- **Who it is:** its manifest (`manifest`: a dict, an `app.toml` or its folder; else `GALAXIA_MANIFEST`, else
  `./app.toml`). Its `[backend]` may be left out, since the program is its own backend.
- **Where it opens:** in `group` (else `GALAXIA_GROUP`, else the group `galaxia claude` starts in), on `folder` for an
  app opened per folder, and its window filed in the folder of the list that `place` names (else `GALAXIA_PLACE`).
- **Its own window:** an app with a window of its own says so (`connect(window=True)`) and brings it forward when the
  user asks to see it (`@galaxia.instances.on_show`). With `connect(launch=True)`, Galaxia can start it again, the
  way it was started, when the user asks to see it while it isn't running.
- **Without Galaxia:** with no Galaxia running, or its connection lost, the program goes on. Its calls raise `Gone`,
  `galaxia.connected` says so, and it connects again by itself, keeping its handlers. Galaxia keeps its manifest, so
  while it isn't running its tools still show to agents, and answer that it isn't running.

Its `[[schedules]]` run on its own clock, connected or not. `galaxia.run()` returns once you call `galaxia.close()`.
An installed app's name is refused: uninstall that app, or name yours differently.

### Calls

`galaxia.at(instance)`, called `here` in the examples, has every call of the definition for that instance. Each call
is named `<part>.<what>` and takes its parameters in order. Each part is a class generated from the definition, in
`galaxia_app/calls.py`, so your editor shows each call's parameters, types and documentation.

| Part | Calls |
|---|---|
| `agents` | `attached`, `list`, `attach`, `detach`, `state`, `states` (a stream), `send`, `answer`, `interrupt`, `transcript`, `start`, `harnesses`, and `tell` (see [Telling agents](#telling-agents)) |
| `events` | `read`, `subscribe` (a stream; `channel=` for one agent's events), `insert`, and `on` (see [Following events](#following-events)) |
| `tools` | `call` |
| `notices` | `send`, `clear` |
| `docs` | The files shared live, edited by the user, the agents and the app together. Needs capability `docs`. |
| `panels` | `tell`, `count` |
| `instances` | (1.3) `close`: the app ends the instance itself, as when the user closes one (for example, a shell that exited) |
| `settings` | `get` |

The unbound `galaxia` object has what belongs to the app as a whole:

- `instances.list()`;
- `data.folder()`, the app's own folder, `<home>/apps/<name>/data`;
- `data.home()`, the home's folder (a home copied elsewhere is another home);
- `settings.get()`;
- `events.on(...)`;
- `galaxia.app` and `galaxia.label`;
- `galaxia.has("<call>")`, which says whether this platform serves a call.

Asking the unbound object for one of an instance's calls raises `Invalid`, which says to use `galaxia.at(instance)`
first.

#### Refusals

A refusal raises `Refused`, `NotFound`, `Invalid` or `Gone`. Each is a `GalaxiaError` with a `kind`. `Busy` is a
`Refused` that may pass later, such as a message to an agent whose terminal is busy or has a dialog open. Retry
`Busy`, and not the others:

```python
try:
    here.agents.send(channel, text)
except Busy:
    later(channel, text)
```

### Handlers

Each registration is a decorator. It also works as a plain call, such as `galaxia.tools.handle("add", fn)`.

| Registration | Called as |
|---|---|
| `@galaxia.tools.handle(name)` | `fn(here, args, caller)`, returning a `ToolResult`, text or JSON. `caller.channel` is the calling agent's channel, or `None` for the user. A call from the panel carries the panel's id in `caller.panel`. |
| `@galaxia.agents.on_attached`, `on_detached` | `fn(here, channel)` |
| `@galaxia.instances.on_open` | `fn(here, args)`, returning `{title?, data?}` |
| `@galaxia.instances.on_close`, `on_sleep` | `fn(here)` |
| `@galaxia.instances.on_folded` | `fn(here, was, title)` |
| `@galaxia.requests.get(path)`, `post(path)`, `route(method, path)` | `fn(here, data, **values)`, for the panel's requests (see [The panel's requests](#the-panels-requests)) |
| `@galaxia.requests.handle` | `fn(here or None, request)`, for any request that no route takes |
| `@galaxia.panels.on_open`, `on_close` | `fn(here, panel)`: a panel of the instance connected, or went away |
| `@galaxia.settings.on_change` | `fn(settings)`: the user changed the app's settings |
| `@galaxia.events.on(types)` | `fn(here, event)`, for each event of each open instance, as it comes (see [Following events](#following-events)) |
| `@galaxia.schedules.on(name)` | `fn(due)`, returning the seconds until a retry, or `None` |
| `@galaxia.commands.handle(name)` | `fn(target)`, returning its own answer. (1.4) Called when the user picks one of the app's `[[commands]]`, on `target`. See [Contributions](#contributions). |
| `@galaxia.edits.guard` | `fn(here, path, caller)`, returning why the agent must not edit the file, or `None`. Needs capability `edit_guard`. |
| `@galaxia.native.on_link` | `fn(link)`, the desktop app's link. Needs capability `native_view`. |
| `@galaxia.takes_over` | `fn(instance)`, returning how much it wants an instance of an app it `replaces` |

### Telling agents

`here.agents.tell(text)` puts `text` in the context of every agent attached to the instance, or of one agent with
`channel=`. It arrives as a `context_stream` message. Its other parameters are optional:

- `source`: the stream the message comes from. By default it is the app's label.
- `timestamp`: by default, now. Giving a message its own time puts it in its place.
- `id`: if given, a message told again (one fetched twice, for example) is stored only once in an agent's channel.

Anything an app puts in agents' context needs capability `context`. That covers `tell`, and `events.insert` of a
`context_stream` or an `environment_update` event, from the backend or the panel.

### Following events

Rather than polling `events.read`, follow the events:

```python
@galaxia.events.on(["notepad.added"])
def added(here, event):                    # each one so far, then each as it is stored, in each open instance
    ...

follower = here.events.on(["user_message"], seen, channel=channel, after=last_row)   # one instance's
follower.close()
```

Each follower keeps its own place (the last row it gave), and subscribes again from there when its stream ends. It
stops when its instance closes.

### Settings

`galaxia.settings.get()` gives `{name: value}` for each `[[settings]]` entry: the user's value, or else its default (or,
the first time, its `from_config` value). The Apps page shows the settings in the app's details and checks each value
against its type.

When the user changes a setting, the backend's `settings.on_change` handler is called with all of them, and so are the
panels' handlers (`galaxia.settings.onChange`).

### Panels opening and closing

`panels.on_open` and `panels.on_close` tell the backend as each panel of an instance connects and goes away: closed,
reloaded, or its page left. The panel's id comes with its requests (`Request.panel`) and its tool calls
(`caller.panel`), so a backend can keep track of what each panel has open and forget it when the panel goes.

## Contributions

(1.4) An app can add to the shared screen without a panel, at Galaxia's own places, much as a VS Code extension
does with `contributes`. [Contributions](app-protocol.md#contributions) in the app protocol lists the points, what a
command picked at each point is given, and the facts that a menu's `when` may test.

Each contribution is shown to the user before the app is installed. None of them changes, hides or restyles another
app's.

```toml
[[commands]]                      # run by its backend, given what it was picked on
name = "tidy"
title = "Tidy the notes"
icon = "sparkle"                  # one of Galaxia's icons, by name
                                  # palette = false: only in the menus that offer it

[[menus]]                         # the command offered in an actor's menu in the list, where `when` holds
command = "tidy"
on = "actor.row"                  # actor.row | actor.pane | task | tab | panel | notice
when = "status == 'idle' && !coordinator"

[[badges]]                        # a mark on actors' rows: badges.set
name = "notes"
title = "Notes about it"

[[status]]                        # an item of the top bar: status.set; pressed, its command runs
name = "kept"
title = "Notes kept"
command = "tidy"
```

| Entry | What it adds |
|---|---|
| `[[commands]]` | A command that the backend runs, given what the user picked it on. `icon` is one of Galaxia's icons, by name. With `palette = false`, the command is only in the menus that offer it. |
| `[[menus]]` | The command offered in a menu, at the point `on` names (`actor.row`, `actor.pane`, `task`, `tab`, `panel` or `notice`), wherever `when` holds. |
| `[[badges]]` | A mark on actors' rows, set with `badges.set`. |
| `[[status]]` | An item in the top bar, set with `status.set`. Pressing it runs its command. |

```python
@galaxia.commands.handle("tidy")
def tidy(target):                       # {"point": "actor.row", "channel": ..., "group": ...}: what it was picked on
    galaxia.status.set("kept", text="4 notes", tip="kept today")                 # the app's own: no instance
    galaxia.at(instance).badges.set("notes", target["channel"], value="4")     # on an agent attached (or, asking
                                                                                # `actors`, any of the group's)
```

- A command runs in the app's own process, and is given only what the user picked it on. The click is the user's
  consent.
- A command is listed in the command palette (⌘⇧Space, or Ctrl+Shift+Space elsewhere) unless it has
  `palette = false`.
- An answer that names a place in the app itself, `{"link": "ag://<app>/<path>"}` (one of its `[[links]]`), is opened
  there, just as a click on that link would open it. A command that needs to ask the user something more shows its
  panel there.
- `status.set` belongs to the app as a whole, with no instance. `badges.set` is called on an instance, for an agent
  attached to it, or for any of the group's agents with capability `actors`.
- A badge is taken off by setting no value. A status item is hidden by setting no text.
- The panel has `galaxia.badges.set` and `galaxia.status.set` too.

## The panel's requests

### Routes

The backend answers its panel's own requests with routes:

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
```

In a route's path, `<name>` matches one segment and `<rest...>` matches the rest of the path. For a GET, the route's
data is the query; for POST, PUT and the other methods, it is the JSON body. A parameter named `request` is given the
`Request` too, with its query, its panel and its raw body.

A route returns JSON or a `Response`. A raised error answers with its status, as `{"error": kind, "message": ...}`:

| Raised | Status |
|---|---|
| `Invalid` | 400 |
| `Refused` | 403 |
| `NotFound` | 404 |
| `Busy` | 409 |
| any other `GalaxiaError` | 500 |

A body that is not JSON is refused with 400 before the function runs, unless the route is `raw`. A raw route is given
the body's bytes as they came, such as a picture or a file:

```python
@galaxia.requests.post("image", raw=True)       # the panel's galaxia.request("image", file): a Blob, sent as it is
def image(here, data):
    return keep(data)                              # data: bytes
```

`requests.handle(fn)` takes whatever no route takes, as `fn(here, request)`.

### Asking from the panel

The panel asks with `galaxia.request`, which names its instance and its panel, and gives back the JSON:

```js
const { notes } = await galaxia.request("count");
await galaxia.request("remind", { after: 5 });                   // a body: POST (or { method: "PUT" })
await galaxia.request("image", file);                            // a Blob, ArrayBuffer or typed array: its bytes
await galaxia.request("remind", { after: -1 }).catch((e) => e.kind);   // "invalid"; e.message, e.status
```

### URLs the panel loads

What the panel's page loads by itself, such as an `<img src>`, a download link or a video, can't go through
`galaxia.request`. `galaxia.url(path, query?)` gives the URL of the backend's `path` for the panel's own instance, in
the form `galaxia.request` asks for it:

```js
img.src = galaxia.url(`file/${encodeURIComponent(name)}`);       // its route "file/<name>"
link.href = galaxia.url("export", { dl: 1 });                    // a query of its own, by name
```

Such a request names no panel: `Request.panel` is `None`.

Some pages the backend serves need their own relative URLs to resolve under their instance, such as a file shown in a
frame with its images beside it (the galaxia-fileedit editor shows files this way). Serve such a page at
`/api/w/<group>/<instance>/<path>` instead. It reaches the same route.

### Answers that are not JSON

- `Response.file_at(path, media_type, filename, download=False)` is a file on disk that the platform serves, with
  ranges, so a video can seek and a large PDF loads in parts. The bytes never go through the app's stdout. The platform
  serves only a regular file under the app's data folder, the instance's folder or the app's own folder (with
  capability `docs`, also under a `root=` that it names). Anything else is refused with 403.
- `Response.stream(items)` is a stream of frames. Each frame is `(head, data)`, a JSON object and either bytes or
  `None`, or a head alone. Galaxia frames them. The panel reads them with `galaxia.stream(path, query)`, an async
  iterator of `{head, data}`, over its own connection to the platform: each frame is a message between those of its
  calls. No HTTP connection is held for the stream, which matters because a browser keeps only six connections to
  an origin.
- `Response.events(items)` sends server-sent events, each `(name, value)`.
- `Response.chunks(items)` sends a body piece by piece.

A stream of frames, as the backend serves it and the panel reads it:

```python
@galaxia.requests.get("frames")
def frames(here, query):
    return Response.stream(({"n": i}, render(i)) for i in range(10))
```

```js
for await (const { head, data } of galaxia.stream("frames")) draw(head.n, data);   // data: a Uint8Array, or null
```

## The panel

In this section, "the page" means Galaxia's own web page, which holds the panels. Notepad's panel connects with the
panel kit:

```html
<link rel="stylesheet" href="/_galaxia/kit.css">    <!-- the theme's colours, and agKit: for a panel that uses them -->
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

The panel's object has the backend's calls under the same names, in camelCase (`docs.clearZone`), and these of its
own:

- `galaxia.request(path, body?, { method, query, keepalive })`, `galaxia.stream(path, query?)` and
  `galaxia.url(path, query?)` reach its backend, as described in [The panel's requests](#the-panels-requests).
  `keepalive` lets a last request outlive the page, such as a save as the panel closes.
- `galaxia.events.on(types, fn, { channel, after })` follows events, keeping its place, and subscribes again whenever
  the panel's connection opens again (after the platform restarted, for example). It returns `{ close(), position }`.
- `galaxia.agents.tell(text, { channel, source, author, timestamp, id })` works as the backend's does.
- `galaxia.has(name)` says whether this platform serves a call here, named as the object has it
  (`"ui.nativePlace"`). Galaxia's page says which `ui` calls it serves: the native views only in the desktop app and
  for an app that asks for `native_view`, and spelling only where the desktop app has it.
- `galaxia.settings.get()` and `galaxia.settings.onChange(fn)`.
- The page's own calls, under `galaxia.ui`:
    - `selection`, `theme` and `actors`, each a stream that starts with the current value. `actors` gives the group's
      actors as the platform's list shows them, and needs capability `actors`.
    - `focus`, `show`, `intent`, `link` and `close`.
    - `requestFocus`, which asks the page to focus the panel's frame, since Firefox won't let a frame's own script
      take focus.
    - (1.3) `mode`, `compactHeight`, `setMode` and `popup`, described below.

A call returns a promise, which is rejected with an `Error` carrying the refusal's `kind`. A stream supports
`for await`, `.on(fn)` and `.close()`.

### The panel library

The panel library is part of the contract. Galaxia serves it on every app's origin, versioned with the protocol:

| Path | What it is |
|---|---|
| `/_galaxia/galaxia.js` | The panel kit: `Galaxia.connect()`. Its types are in `/_galaxia/galaxia.d.ts`. |
| `/_galaxia/kit.js` | `agKit`: `el(tag, attrs, ...kids)`, `ago(t)` and `patch(box, kids)`. Its types are in `/_galaxia/kit.d.ts`. |
| `/_galaxia/kit.css` | The platform's theme colours (`var(--ink)`, `var(--surface)`, ...), light and dark, and a terminal's too: `--term-bg`, `--term-ink`, its 16 colours (`--ansi-black` to `--ansi-bright-white`) and its selection (`--ansi-selection`). |

Any other library, such as a Markdown renderer, a sanitizer or an editor, is the app's own. Bundle it in the panel's
folder, or have the backend serve it: for example, a library's Python package with its panel's code inside, as
galaxia-fileedit does (see [An editor of the shared files](#an-editor-of-the-shared-files)).

[The panel kit](panel-kit.md) describes the package these files come from, and its `FakeGalaxia` for testing a
panel's code.

### Native views

In the desktop app, a panel can keep a native web page over part of itself. This needs capability `native_view`;
the Browser shows its tabs this way.

- `galaxia.ui.nativePlace({target, x, y, w, h, covered})` says where the page goes, in the panel's coordinates, as it
  moves (each frame). `covered` is true while something of the panel's own is over it. `nativePlace(null)` places
  none. `galaxia.has("ui.nativePlace")` says whether the panel can.
- While something covers the page, the desktop app sends a still picture of it (`galaxia.ui.nativeStills`, with items
  `{target, url}`). The panel draws the picture where the page is, under whatever covers it, and then says so with
  `galaxia.ui.nativeDrawn(target)`. The page is then hidden.
- The backend gets the desktop app's link (`native.on_link`): the pages' DevTools protocol, both ways.

### Minimized

The platform minimizes an app's panel as it minimizes an agent's pane, by the same rules:

- with the panel's own button, beside its ×;
- by dragging the bar above or below it past its minimum size;
- panels side by side are always minimized together;
- a panel is never minimized where nothing whole would be left above or below it to take the room.

The panel is told its mode: first the current mode, then each change.

```js
galaxia.ui.mode((mode) => document.body.classList.toggle("compact", mode === "compact"));   // "whole" | "compact"
```

- **With a small form of its own** (`[panel] compact = true`), the panel stays drawn when minimized, as tall as it
  asks. Say the height as the small form's content changes: `galaxia.ui.compactHeight(px)` returns the height it is
  given, clamped by the page to between 28 and 240. The page draws the way back and the panel's × to the right of the
  small form, so the small form needs to keep no corner clear. Notepad's small form shows how many notes it has and
  the latest two.
- **Without a small form**, the page shows a one-line bar in the panel's place: the app's mark (its manifest's `mark`,
  or else its initial), its name, and how many of its instance's notices are open. The panel's frame is kept as it
  is, out of sight, so pressing the bar shows it whole again at once, with its state and scroll as they were. The panel
  is told `"compact"` too.
- `galaxia.ui.setMode("whole" | "compact")` asks for either mode, as the panel's button would. The layout's rules
  still apply, and it returns the mode the panel has now. A small form usually takes the user back with
  `setMode("whole")`.
- Where the panel can be minimized, the page draws its minimize button beside the ×, and the corner the panel keeps
  clear, `var(--ag-corner)`, grows to cover both: 72px, or 40px with the × alone. The kit sets it as the page says.

### Popups

A popup is the app's own page again, in a second frame: the same entry, on its own origin, so one bundle serves both.
The page places it outside the panel, over everything else, as a hover card or a drop-down. Name each popup in the
manifest (`[panel] popups = ["notes"]`) and open it from the panel:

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

- While a panel of the app is open, the page keeps a frame of the app's popup page loaded and waiting, so a popup
  opens at once. Keep the popup's page light, and draw from what the panel sends.
- A popup is as tall as its body, margins included, within the range asked. Let its body grow with its content.
- One popup is open at a time. Opening another closes it, and so does its panel being minimized, closed or hidden.
- A popup has the page's `ui` calls that act on the page (`focus`, `show`, `intent`, `link` and the theme) and its
  backend's requests (`galaxia.request`, `stream` and `url`). It has no connection of its own, so it is never one of
  the instance's panels: it gets no `panel_opened` and no panel tool calls. For anything else, it asks the panel that
  opened it.
- In the desktop app, a popup is shown over a native page (the Browser's) only once that page is out of sight under
  its still picture.

### Dragging

(1.4) `galaxia.ui.drag(item, x, y)`, called while a press is held (on its `pointerdown`, or a move after it), drags
`item` out of the panel. The page draws the item's label under the pointer, and the call resolves with where it went,
`{dropped, on}`. An item is `{kind, label?, ...}`, with these kinds:

| `kind` | Its fields |
|---|---|
| `actor` | `channel`, `group` |
| `file` | `path` |
| `link` | `href` |
| `text` | `text` |
| `<app>.<what>` | the app's own |

`galaxia.ui.onDrop((item, x, y) => took)` takes what is dropped on the panel, and returns whether it took it. A drop
can be another panel's drag, or the page's own (an actor's row in the list). A panel with no `onDrop` handler is no
place to drop. The page itself takes an actor (it shows it), and a link or a file (it opens them, as a click would).

## Capabilities

An app's `[capabilities]` say what it may call beyond its own events, tools and panel. The platform checks every call
against them, from the backend and the panel alike, and shows them to the user before installing the app.
[The capability check](app-protocol.md#the-capability-check) in the app protocol gives its exact rules.

| Capability | What it lets the app do |
|---|---|
| `context` | Put what it says in the context of the agents that may use it: `agents.tell`, and `events.insert` of `context_stream` or `environment_update`. |
| `message_agents` | Message, answer and stop the agents attached to it, and start one attached. |
| `message_actors` | Message any actor of the group (`"gatherer"` reaches its coordinator agent, started if it has none), start one not attached, and use `ui.show`. |
| `actors` | Call `agents.list(all=True)` and `agents.states(all=True)`, read the state of an agent not attached, and use `ui.actors`. |
| `transcript` | Read its attached agents' transcripts. |
| `reads = [...]` | Read event types besides its own and the context types. |
| `notify` | Use `notices.*`. |
| `docs` | Use `docs.*`, and serve a file under a root it names. |
| `edit_guard` | Refuse its agents' own edit tools on files it holds (`edits.guard`). |
| `native_view` | Keep a native web view over its panel in the desktop app (`ui.native_*`, `native.on_link`). |
| `chat`, `home`, `organize`, `layout`, `config`, `manage_apps`, `notifications`, `contributions` | The system tier's, for an app that comes with Galaxia alone (see below). |

## The system tier

Besides the public contract, Galaxia has a system tier: calls that only its own apps may make. Those apps are first
party, shipped with Galaxia in the `apps/` folder of its repository (Chat, the Sidebar, Settings and others). The
system tier has capabilities of its own:

- `chat`, `home`, `organize`, `layout`, `config`, `manage_apps` and `notifications`;
- `contributions`, for drawing other apps' contributions at its places and running a command picked there.

A first-party app may also draw in one of the screen's own places, with `[panel] slot`: `side`, `overlay`, `corner` or
`new_tab` (see [Slots and dragging](app-protocol.md#slots-and-dragging) in the app protocol).

The system tier is versioned with Galaxia itself and changes without notice, in any commit, because its only callers
are built and tested with it in the same repository. It is not part of the protocol: none of it is in a version's
schema, in `calls.py` or in `galaxia.d.ts`. Any other app is refused each system call, whatever its manifest asks, and
installing an app whose manifest asks for a system capability is refused, with the reason.

Galaxia's own apps reach the system tier through `galaxia_app.system`, with `system.at(here)`. A backend's own calls,
bound to no instance, use `system.of(galaxia)`, and each call names its agent's `group`; an app whose panels are bound
to no instance, such as Chat, makes its calls this way. On the panel's side it is `galaxia.system`, declared in
`galaxia-system.d.ts` beside `galaxia.d.ts`. A test makes its app first party by putting the app's folder in a folder
that `GALAXIA_FIRST_PARTY_APPS` names.

## An editor of the shared files

An app that shows a folder's files and edits them with the user and its agents doesn't need to write its own editor.
galaxia-fileedit is one: a library of its own, not part of Galaxia, built on the platform's primitives: the shared
files (`docs`), the edit guard (`edit_guard`) and files served by the platform (`Response.file_at`).

Its backend, `galaxia_fileedit.FileEdit(galaxia, ...)`, is made in the app's `setup` and registers its handlers on the
`galaxia` object: its panel's requests (`edit/...`), its agents' file tools, the guard on their own edit tools, and its
mode. It serves its panel's code from the app's own origin, through its route `fileedit/...` (the panel's
`/api/fileedit/...`).

An app depends on galaxia-fileedit at a pinned version, as a git URL with a tag in its `pyproject.toml` dependencies,
and its panel imports its modules from there. Galaxia's Files app and its LaTeX editor are built on it. Its own README
explains how to use it.

## Testing

### Unit tests

`galaxia_app.testing.FakeGalaxia(setup, folder=".")` gives `setup` an object backed by an in-memory Galaxia. The fake
checks every call as the platform does, against the app's manifest, and records what the app did:

```python
import os, unittest
from galaxia_app.testing import FakeGalaxia
from notepad.backend import setup

FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # where its app.toml is

class NotepadTest(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGalaxia(setup, folder=FOLDER)
        self.addCleanup(self.fake.close)
        self.inst = self.fake.open(folder=FOLDER)

    def test_add(self):
        self.assertEqual(self.fake.text(self.inst, "add", {"text": "milk"}, "c1"), "kept: milk")
        self.assertEqual(self.fake.events("notepad.added"), [{"text": "milk"}])
        self.fake.attach(self.inst, "c1")
        self.assertEqual(self.fake.request(self.inst, "GET", "count").json()["notes"], 1)
```

- The fake drives every handler: `open`, `attach`, `tool`, `request` (with `panel=` to ask as a panel would),
  `panel_open`, `panel_close`, `set_settings`, `scheduled` and the rest.
- It answers every call (`fake.home`, `fake.settings`, `fake.states`, ...). Use `FakeGalaxia(setup, data=...,
  home=...)` for the folders that `setup` itself reads.
- (1.4) `fake.command(name, target)` runs a command as the user picks it, and is refused where the manifest doesn't
  offer it. `fake.badges` and `fake.status` are what the app set.
- `fake.reattach()` attaches the app again, as the platform does after the stream to its process dropped.

Run the tests from the app's folder with `python -m unittest discover -s tests`, or from anywhere after
`pip install -e .`.

### Conformance

Run the conformance check against the backend's command:

```sh
python -m galaxia_app.conformance --app . -- python -m notepad.backend
```

### Against a real platform, and in a browser

`galaxia.testing` runs an app against a real platform and in a browser; [Testing an app](testing-an-app.md)
describes it.

- `HomeBase` with `Platform(apps=["."])` runs Python tests. `d.panel_tool(...)` calls a tool that the panel answers, as
  an agent would, and `Panel` plays a panel.
- `python -m galaxia.testing.serve --app .`, with Galaxia's Playwright helpers, runs browser tests in Chromium, Firefox
  and WebKit. `holdCalls` holds the calls a panel makes, such as a message to an agent that the test home can't
  deliver.

Notepad's `e2e/` folder and `playwright.config.ts` are set up this way.

## Packaging

Lay the backend out as a Python package (`notepad/`), with a `pyproject.toml` that names the project, and a manifest
command that names the module (`python -m notepad.backend`). Its modules then import by their package's name, both in
its process and in its tests.

List the backend's dependencies in `pyproject.toml`, under `[project] dependencies`; a `requirements.txt` works too.
Leave `galaxia_app` out, because Galaxia gives each app its own copy.

## Versions

The protocol's version is `<major>.<minor>`, currently 1.4. Within a major version, new versions only add: a call, an
optional parameter, a handler, or a key of an answer. The protocol's definition records the version each call came in
(`since`) and what each minor version added (`added`); see [Versions](app-protocol.md#versions) in the app protocol.

- An app names the version it needs in its manifest (`galaxia = "1.3"`). An older platform refuses to install it, and
  says why.
- The two sides refuse each other when their major versions differ.
- Where a call is newer than the app's minimum version, check for it first. In the panel, use
  `galaxia.has("ui.requestFocus")`, with the call's camelCase name (the definition's name, `ui.request_focus`, works
  too). In the backend, use `galaxia.has("agents.interrupt")`.

## Installing

- **While developing**, add the folder that contains the app to `GALAXIA_APPS_PATH` and restart the platform.
- **To install** the app, run `galaxia apps install <folder | git URL>`, or use the Apps page in Settings. Either one
  shows what the app may do and asks first, then copies the app to `<home>/apps/<name>`, where `<home>` is Galaxia's
  home, `~/.galaxia`.
- **An app with dependencies** gets its own environment at `<folder>/.venv` when it is installed, with `galaxia_app`,
  the `galaxia_interface` package it is built on, and the app's dependencies in it. An app laid out as a package has
  its folder installed in that environment too, as `pip install -e .` would install it.
- **An app with no dependencies** runs on Galaxia's own Python.
- **A TypeScript app** needs nothing installed. Its backend is one built file with its dependencies in it, run on the
  Node found on PATH, and its `node_modules` are not copied. See
  [TypeScript backends](typescript-backends.md#building-installing-and-running).

Galaxia comes with only its own apps (in its `apps/` folder: Settings, the Launcher and others). Its index lists the
apps that the Apps page in Settings offers. `galaxia apps install <name>` installs one of them by its name, and a new
home installs those marked `default` from git on its first run. Each app in the index is a repository of its own, set
up as [Testing an app](testing-an-app.md) describes, with its tests, its CI against Galaxia, and its panel's lint.
