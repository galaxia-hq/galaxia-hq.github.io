---
title: Writing an app
---

This guide covers everything you specify when you write a Galaxia app: its manifest, its backend and its panel. It is
for developers who have Galaxia installed and want to build an app of their own. The backend can be written in Python
or in TypeScript, and each example has a tab for each; the language you pick is kept across the docs.

This page is about the usual app: a panel the user sees in a task, beside the agents' conversations, and tools those
agents call. Some apps do something else, such as adding a command to an actor's menu or running before each model
call. Each of those has a page of its own, listed under [Other kinds of app](#other-kinds-of-app).

## What an app is

An app is a folder with up to three parts:

| Part | What it is | When it is needed |
|---|---|---|
| The manifest, `app.toml` | What the app is, what it gives agents, and what it may do. | Always. |
| The backend | A program of its own, in Python or TypeScript, that talks to Galaxia over its standard input and output. | For anything that runs on the computer: tools, the panel's requests, schedules. An app whose tools its panel answers needs none. |
| The panel | A web page that Galaxia shows in a task. It talks to Galaxia over a WebSocket on the app's own origin. | For anything the user sees. |

The backend and the panel use the same `galaxia` object, at protocol version 1.11. That object is defined once, as
data, by Galaxia's app interface: every call, the wire format, the manifest's format, the capability rules, and test
vectors for them. [The app protocol](app-protocol.md) is its specification. The libraries are built on it:

- **Python:** `galaxia_app`, built on `galaxia_interface`. Together they are the Python SDK, which is installed with
  Galaxia. You can also install it on its own from a checkout of Galaxia, with `pip install galaxia/sdk`. An app
  imports only `galaxia_app`.
- **TypeScript:** `@galaxia/app`, built on the protocol's core, `@galaxia/protocol`. For now it is a package in
  Galaxia's own workspace (see [Packaging and installing](#packaging-and-installing)).
- **The panel:** the panel kit, which Galaxia serves to every panel at `/_galaxia/` (see
  [The panel library](#the-panel-library)).

Features marked (1.3), (1.4) and so on came in that version of the protocol. See [Versions](#versions) for how to use a
feature newer than the version your app asks for.

### The examples

The examples are two of Galaxia's test apps, in its repository. Notepad (`tests/apps/notepad/`) is a notepad that the
user and their agents share, with its backend in Python. Memo (`tests/apps/memo/`) is the same backend in TypeScript.
To start an app, copy one's layout:

<div class="langs" markdown>

```text
notepad/
  app.toml                the manifest
  pyproject.toml          the backend as a Python package: its name, its dependencies
  notepad/__init__.py
  notepad/backend.py      the backend: setup(galaxia), and the program that runs it
  panel/index.html        the panel
  tests/test_notepad.py   its unit tests (FakeGalaxia)
  e2e/                    its browser tests (Playwright)
```

```text
memo/
  app.toml                the manifest: [backend] command = ["node", "dist/backend.mjs"]
  package.json            its dependencies (@galaxia/app among them) and its build
  build.mjs               bundles src/main.ts and its imports into dist/backend.mjs
  src/backend.ts          setup(galaxia): what it answers
  src/main.ts             the program: connect, setup, run
  src/backend.test.ts     its unit tests (FakeGalaxia)
  panel/index.html        the panel, as any app's
  dist/backend.mjs        what is built, and what runs
```

</div>

### Python and TypeScript

The two SDKs have the same calls and the same handlers. They differ only as their languages do:

| | Python | TypeScript |
|---|---|---|
| Names | `snake_case`: `agents.on_attached`, `docs.clear_zone` | `camelCase`: `agents.onAttached`, `docs.clearZone` |
| Handlers | Decorators, such as `@galaxia.tools.handle("add")`, or plain calls | Calls: `galaxia.tools.handle("add", fn)` |
| Calls | Return their answer. Each handler runs in a thread of its own. | Return a promise. Handlers may be async. |
| Optional parameters | Keywords: `channel=channel` | One object after the required parameters: `{ channel }` |
| Refusals | Raised | Rejected |

This page names the backend's calls and handlers in their Python form. The panel is a web page, so its calls are named
in camelCase.

## The manifest

The manifest says what the app is, what it gives agents and what it may do. Notepad's:

```toml
name = "notepad"
label = "Notepad"
version = "1"
description = "a notepad you and your agents share"
instances = "per-folder"          # one | per-folder | per-checkout | per-repository | many
access = "task"                   # task | group
galaxia = "1.3"                   # the protocol version it needs
instructions = """Notepad is a notepad the user sees beside your conversation. notepad_add keeps a note there..."""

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
description = "A note kept: {text}; `by` the agent's channel, or user."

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

The tables below list every key, by what it specifies. Only `name` is required. A key that the manifest's format
doesn't have is refused, not skipped.

### Who the app is

| Key | Meaning |
|---|---|
| `name` | The app's name, in lower case letters, digits and `_`. Its tools are named `<name>_<tool>`, and its events `<name>.<what>`. Required. |
| `label` | The name the user sees. By default, its `name`. |
| `version` | The app's own version. |
| `description` | What the app is, in a few words. |
| `mark` | An SVG file in the app's folder: the app's mark on its menu entry, on the bar of its minimized panel, and on the avatar of an agent it starts. |
| `galaxia` | The protocol version the app needs, such as `"1.3"`. A Galaxia of another major version, or of an older minor one, refuses to install or run it, and says why. See [Versions](#versions). |

### Where it opens

| Key | Meaning |
|---|---|
| `instances` | How many instances the app has: `one` (one for each group), `per-folder`, `per-checkout` (one for each git checkout), `per-repository` (one for each git repository, which its worktrees share) or `many`. |
| `access` | Who may use an instance: `"task"` for the agents in its task, or `"group"` for every agent in the group. A coordinator agent may use every instance of the groups it is over, either way. |
| `on_task` | What adding the app to an actor or a task does: `"join"` puts it in the task with its agents attached, `"folder"` opens it at the actor's folder, beside the task, and `"no"` doesn't add it. By default, `"join"` for `access = "task"` and `"no"` for `"group"`. |
| `[agent]` | `offered = true` lets the user open the app with an agent of its own. The menu lists it as "Notepad…", and `galaxia actors new --notepad` starts one. `name` is that agent's name, by default `"{app} · {folder}"`: the app's label, and the name of the instance's folder. |
| `replaces` | Apps this one takes the place of. Their instances are taken over by this app, as its `takes_over` handler says (see [Handlers](#handlers)). |
| `folded` | One sentence the user reads when two groups are merged, saying what the app does with the merged group's instance. `{from}` and `{to}` are the two groups. |

### What agents are told and given

| Key | Meaning |
|---|---|
| `instructions` | What the app's agents are told about it. |
| `instructions_file` | The instructions in a file of the app's folder, in place of `instructions`. |
| `[[tools]]` | A tool that agents call, named `<app>_<name>`: Notepad's `add` is `notepad_add`. `description` is what agents read about it, and `input_schema` is the JSON Schema of its arguments. `handled_by` says what answers it: `"backend"`, the default, or `"panel"`. See [Tools](#tools). |
| `tools_file` | More tools, written by a build: a JSON list of `[[tools]]` tables, in a file of the app's folder. They come after the tools listed. |
| `[[links]]` | A form of `ag://<app>/<path>` link that an agent can write in a reply, such as `ag://notepad/note/3`, which opens the panel there. `form` is its path: words, `<name>` for one segment, and a last `<name...>` for the rest of the path. `about` tells agents what the link means. `paths = true`, on the form `file/<path...>` alone, makes the app open a file's path that an agent writes with no app named. See [Intents, links and notices](#intents-links-and-notices). |
| `[[messages]]` | (1.10) The app's own messages to its agents, and how Chat draws them. See [Messages](#messages). |
| `asked` | How the list shows what an agent was asked, when the app writes the agent's messages. In a message that holds `when`, it is the first group of `pattern`, a regular expression; in any other, it is `otherwise`. |

### What it records

| Key | Meaning |
|---|---|
| `[[events]]` | An event type of the app's own, in the group's log. `name` is `<app>.<what>`, `properties` are the properties it is looked up by, and `description` says what it holds. See [Events](#events). |

### What runs, and where it draws

| Key | Meaning |
|---|---|
| `[backend] command` | The command that runs the backend, in the app's folder. A first `"python"` is the Python of the app's own environment, or else Galaxia's. A TypeScript backend runs as `["node", "dist/backend.mjs"]`. |
| `[panel] entry` | The panel's page, a file of the app's folder. |
| `[panel] compact` | (1.3) When minimized, the panel draws a small form of its own. See [Minimized](#minimized). |
| `[panel] popups` | (1.3) The names of the popups that the panel opens. See [Popups](#popups). |
| `[panel] slot` | (1.4) Where the panel draws. `"panel"`, the default, is a panel of a task. The other slots are the screen's own places, for [Galaxia's own apps](galaxias-own-apps.md) alone. |
| `[[schedules]]` | Work the backend does on its own, at set times. See [Schedules](#schedules). |

### What the user sets

| Key | Meaning |
|---|---|
| `[[settings]]` | Something the user sets for the app on the Apps page: its `name`; its `label` (by default, its name); its `type`, which is `string`, `path`, `boolean`, or `choice` with `choices`; its `default` (by default `""`, false, or a choice's first); and its `description`. `from_config = "<section>.<key>"` is a key of the home's `config.toml` whose value the setting takes the first time, when the user has never set it, so an app that moves a setting out of `config.toml` keeps the user's value. See [Settings](#settings). |

### What it opens

| Key | Meaning |
|---|---|
| `[[handles]]` | An intent the app takes, for the given `types`. Notepad's means that a Markdown file asked for opens in Notepad. See [Intents, links and notices](#intents-links-and-notices). |

### What it may do

| Key | Meaning |
|---|---|
| `[capabilities]` | What the app may do beyond its own events, tools and panel. Each is shown to the user before the app is installed. See [Capabilities](#capabilities). |

### Keys of other kinds of app

| Keys | Described in |
|---|---|
| `[[commands]]`, `[[menus]]`, `[[badges]]`, `[[status]]` | [Contributions](contributions.md) |
| `[context_source]` | [Context sources](context-sources.md) |
| `[executor]` | [Executors](executors.md) |
| `[panel] slot` other than `"panel"`, and the system tier's capabilities | [Galaxia's own apps](galaxias-own-apps.md) |

### Older keys

Galaxia still reads these, so that an older manifest stays valid:

- `offer`, the older name of `access`: `"always"` is `"group"`, and `"attached"` is `"task"`.
- `[agent] start`, the older name of `[agent] offered`.
- `[[pollers]]`, from protocol 1.0 to 1.4. Nothing runs them now; [context sources](context-sources.md) took their
  place.
- `[backend] python`, a `"module:Class"` that ran in the platform's own process. The platform no longer runs these, so
  give the backend a `command`.

### How a manifest is checked

Galaxia checks a manifest when it installs the app and each time it reads it. It refuses one that is wrong, saying
where, as in `app.toml: tools[0].name: ...`. Besides each key's type, it checks that:

- the protocol that `galaxia` asks for is one this Galaxia can run. This is checked before anything else, so an app
  that needs a newer Galaxia is refused for that reason, and not for a key only the newer protocol knows;
- no name is given twice: tools, event types, an event's properties, link forms, schedules and settings;
- a tool's name, as agents see it (`<app>_<tool>`), is 64 characters at most;
- a tool that the backend answers has a `[backend]`, and one that the panel answers has a `[panel]`;
- the files it names (`[panel] entry`, `mark`, `instructions_file`, `tools_file`) are in the app's folder, and exist;
- `asked.pattern` is a regular expression, a schedule's `every` is one minute at least and its `timezone` a time zone,
  `replaces` doesn't name the app itself, and a setting's `default` is a value of its type.

## The backend

The backend is a plain program. It connects, registers what it answers on the `galaxia` object, and runs:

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

```ts
// src/backend.ts
import path from "node:path";
import { ToolResult, type Galaxia } from "@galaxia/app";

export function setup(galaxia: Galaxia): void {
  // a test calls it with FakeGalaxia's object
  galaxia.instances.onOpen((here) => ({ title: path.basename(here.instance.folder || "") || "Memo" }));

  galaxia.tools.handle("add", async (here, args, caller) => {
    // here = galaxia.at(the instance the call is on)
    await here.events.insert([
      { type: "memo.added", payload: { text: args.text }, properties: { by: caller.channel || "user" } },
    ]);
    await here.panels.tell({ said: `kept: ${args.text}` }); // to every open panel of the instance
    return `kept: ${args.text}`; // text, JSON, a ToolResult, or ToolResult.error(...)
  });

  galaxia.agents.onAttached(async (here, channel) => {
    await here.agents.tell("The memo holds: ...", { channel }); // into that agent's context
  });

  galaxia.requests.get("count", async (here) => ({
    // its panel's galaxia.request("count")
    notes: (await here.events.read(["memo.added"])).length,
  }));
}

// src/main.ts: what the manifest's command runs, once built
import { connect } from "@galaxia/app";
import { setup } from "./backend.ts";

const galaxia = await connect(); // the hello; every later connect() gives the same object
setup(galaxia);
await galaxia.run(); // served until the platform closes the connection
// what follows run() is the program's cleanup
```

</div>

Keeping `setup` apart from the program lets the unit tests call it with a fake Galaxia (see [Testing](#testing)).

### How it runs

The platform starts the backend in the app's folder when it is first needed, and restarts it if it dies. A call to a
handler that arrives before `galaxia.run()` waits for it, so everything `setup` registers is in place first. Whatever
the app keeps (Notepad keeps its open panels and its settings), `setup` keeps, in its closure or wherever it likes.

- **In Python,** each handler runs in a thread of its own, and every call is safe from any thread.
- **In TypeScript,** handlers may be async, and each call is answered on its own, so the app can ask Galaxia something
  while Galaxia waits for its tool's answer. Once `run()` resolves, let go of whatever keeps the process alive, such as
  a server or an interval (`unref()` a timer that shouldn't keep it alive). Otherwise the platform ends the process 5
  seconds after closing its standard input.

When the platform holds a backend through a supervisor, it may attach the backend again in the middle of a session,
after the stream to it dropped. The SDK handles this itself (see [Reattaching](app-protocol.md#reattaching) in the app
protocol): each call that is waiting fails with `Gone`, each stream ends, and the app's handlers and state carry on as
they were.

The same program can also be started by you rather than by Galaxia, and connect to Galaxia by itself. See
[Apps outside Galaxia](apps-outside-galaxia.md).

### Standard output belongs to the protocol

Import the SDK before anything that prints. In a process that the platform started, the import takes standard input
and output for the protocol, so anything printed later (yours, a library's or a child process's) goes to the app's log,
`<home>/apps/<name>/log`.

The backend's child processes inherit neither the connection nor the platform's mark (`GALAXIA_APP`), so a child
process that imports the SDK is not an app: its `connect()` fails with a `GalaxiaError` of kind `not_started`.

### Calls

`galaxia.at(instance)`, called `here` in the examples, has every call of the definition for that instance. Each call is
named `<part>.<what>`. The calls are generated from the definition (Python's in `galaxia_app/calls.py`, TypeScript's
as `@galaxia/app`'s types), so your editor shows each call's parameters, types and documentation.

| Part | Calls |
|---|---|
| `agents` | `attached`, `list`, `attach`, `detach`, `state`, `states` (a stream), `send`, `answer`, `interrupt`, `transcript`, `start` and `harnesses`; and `tell` (see [Telling agents](#telling-agents)) |
| `events` | `read`, `subscribe` (a stream; `channel=` for one agent's events) and `insert`; and `on` (see [Events](#events)) |
| `tools` | `call` |
| `notices` | `send` and `clear`: notifications to the user. Needs capability `notify`. |
| `panels` | `tell` (a message to every open panel of the instance) and `count` |
| `instances` | (1.3) `close`: the app ends the instance itself, as when the user closes one (for example, a shell that exited) |
| `settings` | `get` |
| `docs` | The files shared live, edited by the user, the agents and the app together. Needs capability `docs`. See [An editor of the shared files](#an-editor-of-the-shared-files). |
| `edits` | (1.6) `check`: whether an agent may change a file now, by the same edit guard its own edit tools are held to. Ask it before changing a file for an agent. |
| `machines` | (1.6) `port`: a port of the instance's machine, or of another, reachable from here. Needs capability `machines`. |
| `badges` | (1.4) `set`: see [Contributions](contributions.md). |

The unbound `galaxia` object has what belongs to the app as a whole:

- `instances.list()`, the app's open instances, in every group;
- `data.folder()`, the app's own folder, `<home>/apps/<name>/data`;
- `data.home()`, the home's folder (a home copied elsewhere is another home);
- `settings.get()` and `events.on(...)`;
- (1.4) `status.set(...)`, for a [contribution](contributions.md) in the top bar;
- (1.6) `machines.list()`, `machines.add(...)` and `machines.remove(...)`: the machines Galaxia reaches, with capability
  `machines`;
- `galaxia.app`, `galaxia.label`, and in TypeScript `galaxia.protocol`;
- `galaxia.has("<call>")`, which says whether this platform serves a call.

Asking the unbound object for one of an instance's calls fails with `Invalid`, which says to use `galaxia.at(instance)`
first. In TypeScript, `galaxia.at(id)` given an instance's id, rather than one of the instances that
`instances.list()` returns, returns a promise of the instance, looked up.

#### Refusals

A refusal fails with `Refused`, `NotFound`, `Invalid` or `Gone`, each a `GalaxiaError` with a `kind`. `Busy` is a
`Refused` that may pass later, such as a message to an agent whose terminal is busy or has a dialog open. Retry `Busy`,
and not the others:

<div class="langs" markdown>

```python
from galaxia_app import Busy

try:
    here.agents.send(channel, text)
except Busy:
    later(channel, text)
```

```ts
import { Busy } from "@galaxia/app";

try {
  await here.agents.send(channel, text);
} catch (e) {
  if (e instanceof Busy) later(channel, text);
  else throw e;
}
```

</div>

### Handlers

These are all the handlers a backend can register. Each is given `here`, the instance it is about, where there is one.

| Handler | Called as | When |
|---|---|---|
| `tools.handle(name)` | `fn(here, args, caller)`, returning the tool's answer | An agent, or the panel, calls one of the app's tools. See [Tools](#tools). |
| `agents.on_attached`, `on_detached` | `fn(here, channel)` | An agent is attached to the instance, or detached. Tell it what it needs to know. |
| `instances.on_open` | `fn(here, args)`, returning `{title?, data?}` | A new instance opens. |
| `instances.on_close`, `on_sleep` | `fn(here)` | The instance closes, or its task closes and the instance is kept with nothing run for it. |
| `instances.on_folded` | `fn(here, was, title)` | Group `was` was merged into the instance's group. |
| `requests.get(path)`, `post(path)`, `route(method, path)` | `fn(here, data, ...)` | The panel asks the backend something. See [The panel's requests](#the-panels-requests). |
| `requests.handle` | `fn(here or None, request)` | A request that no route takes. |
| `panels.on_open`, `on_close` | `fn(here, panel)` | A panel of the instance connects, or goes. See [Panels opening and closing](#panels-opening-and-closing). |
| `settings.on_change` | `fn(settings)` | The user changes the app's settings. See [Settings](#settings). |
| `events.on(types)` | `fn(here, event)` | An event of these types is stored, in any open instance. See [Events](#events). |
| `schedules.on(name)` | `fn(due)`, returning the seconds until a retry, or nothing | One of the app's `[[schedules]]` is due. See [Schedules](#schedules). |
| `edits.guard` | `fn(here, path, caller)`, returning why the agent must not edit the file, or nothing | An agent is about to edit a file with its own tools. Needs capability `edit_guard`. |
| `takes_over` | `fn(instance)`, returning how much it wants the instance | An instance of an app it `replaces` is open. |
| `native.on_link` | `fn(link)` | The desktop app's link to the native pages: their DevTools protocol, both ways. Needs capability `native_view`. See [Native views](#native-views). |
| `commands.handle(name)` | `fn(target)` | (1.4) The user picks one of the app's commands. See [Contributions](contributions.md). |
| `instances.on_show` | `fn(here, link)` | (1.8) The user asks to see an app with a window of its own. See [Apps outside Galaxia](apps-outside-galaxia.md). |

A handler that raises a `GalaxiaError` answers with its kind, and a tool's error reaches its agent as an error result.
Any other error answers too, with kind `"error"`, and its traceback goes to the app's log.

### Tools

`tools.handle(name)` answers one of the manifest's `[[tools]]`:

- **Its answer** is text, JSON, or a `ToolResult`. `ToolResult.error(text)` is an error that the agent reads as one. In
  TypeScript, returning nothing answers "done".
- **`caller`** says who called: `caller.channel` is the calling agent's channel, or `None` for the user; `gatherer`,
  `harness` and `folder` are its group, its harness and its folder. (1.2) A call from the panel carries the panel's id
  in `caller.panel`.
- **The argument `instance`** is Galaxia's own. For an agent attached to more than one instance of the app, it says
  which one, and `here` is bound to that instance. Don't give an argument of your own that name.

A tool with `handled_by = "panel"` is answered by the panel, from what it shows: see
[Tools the panel answers](#tools-the-panel-answers).

### Telling agents

An app gives its agents information in two ways:

- **`here.agents.tell(text)`** puts `text` in the context of every agent attached to the instance, or of one with
  `channel=`. It arrives as a `context_stream` message in the agent's conversation. Its other parameters are optional:
  `source`, the stream it comes from (by default, the app's label); `author`; `timestamp` (by default, now; giving a
  message its own time puts it in its place); and `id`, so that a message told again (one fetched twice, for example)
  is stored only once.
- **`here.agents.send(channel, text)`** sends a message as the user does from Chat, and the agent answers it. It needs
  capability `message_agents` for an agent attached to the instance, and `message_actors` for any other actor of the
  group (`"gatherer"` reaches the group's coordinator agent, started if it has none).

Anything an app puts in agents' context needs capability `context`. That covers `tell`, and `events.insert` of a
`context_stream` or an `environment_update` event, from the backend or the panel.

### Messages

(1.10) A message that the app sends its agents can say what it is, so that Chat draws it as the app's own message
rather than as the user's. Declare each kind in the manifest:

```toml
[[messages]]
kind = "reminder"                 # named in what the app sends
shape = "notice"                  # notice | yours | inline
line = "Reminder: {note}"         # each {field} filled from the message's fields, as plain text
open = "ag://notepad/note/{n}"    # where a click on it goes
```

| Key | Meaning |
|---|---|
| `kind` | The message's kind, which the app names when it sends one. |
| `shape` | How Chat draws it. `"notice"` is one quiet line with the app's mark; opened, it shows the words the agent was given. (1.11) `"yours"` is the user's own words, which the app carries, drawn as the user's message, with `line` as its source above them. (1.11) `"inline"` is never drawn in the conversation: the app draws it where it belongs. |
| `line` | The notice's line, or a `yours` message's source. Each `{field}` is filled from the message's fields, as plain text, never as Markdown. Empty: the words' first line, or for `yours`, the app's label. |
| `open` | Where a click on it goes: an `ag://` link, with its `{field}`s filled. Empty: nowhere. |
| `by_user` | (1.11) The words are the user's own, carried by the app, so the message counts as the user's: a turn the user started. A `yours` message's must be true. By default, false. |

(1.11) Send one with `agents.send`'s `kind` and `fields`:

<div class="langs" markdown>

```python
here.agents.send(channel, "The note 'milk' is due.", kind="reminder", fields={"note": "milk", "n": "3"})
```

```ts
await here.agents.send(channel, "The note 'milk' is due.", { kind: "reminder", fields: { note: "milk", n: "3" } });
```

</div>

The message is kept as the app's, whichever way it reaches the agent: typed into its terminal, or held until its turn
ends. A kind that the manifest doesn't declare is refused. A `context_stream` note says the same with `said` in its
payload, `{kind, fields}`.

### Events

An app keeps what it does as events in the group's log, of the types its `[[events]]` declare. `here.events.insert`
stores them, and `here.events.read` reads them back. An app may read its own types, the context types, and the types
its capability `reads` names.

Rather than polling `events.read`, follow the events:

<div class="langs" markdown>

```python
@galaxia.events.on(["notepad.added"])
def added(here, event):                    # each one so far, then each as it is stored, in each open instance
    ...

follower = here.events.on(["user_message"], seen, channel=channel, after=last_row)   # one instance's
follower.close()
```

```ts
galaxia.events.on(["memo.added"], (here, event) => {
  // each one so far, then each as it is stored, in each open instance
});

const follower = here.events.on(["user_message"], seen, { channel, after: lastRow }); // one instance's
follower.close();
```

</div>

Each follower keeps its own place (the last row it gave), and subscribes again from there when its stream ends. It
stops when its instance closes.

### Settings

`galaxia.settings.get()` gives `{name: value}` for each of the manifest's `[[settings]]`: the user's value, or else its
default (or, the first time, its `from_config` value). The Apps page shows the settings in the app's details, and checks
each value against its type.

When the user changes a setting, the backend's `settings.on_change` handler is called with all of them, and so are the
panels' handlers (`galaxia.settings.onChange`).

### Schedules

A schedule is work the backend does on its own, at set times:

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

The handler is given the time the run was due, and returns the seconds until Galaxia should try again, or nothing when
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

### Panels opening and closing

`panels.on_open` and `panels.on_close` tell the backend as each panel of an instance connects and goes away: closed,
reloaded, or its page left. The panel's id comes with its requests (`request.panel`) and its tool calls
(`caller.panel`), so a backend can keep track of what each panel has open, and forget it when the panel goes.

`here.panels.tell(message)` sends a message to every open panel of the instance, which a panel takes with
`galaxia.ui.onMessage`.

### The panel's requests

The backend answers its panel's own requests with routes:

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
- **Anything else:** `requests.handle(fn)` takes any request that no route takes, as `fn(here, request)`.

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
| `Response.file_at(path, media_type, filename, download=False)` | A file on disk that the platform serves itself, with ranges, so a video can seek and a large PDF loads in parts. The bytes never go through the app's standard output. The platform serves only a regular file under the app's data folder, the instance's folder or the app's own folder (with capability `docs`, also under a `root=` that it names). Anything else is refused with 403. In TypeScript, `Response.fileAt(path, { mediaType, filename, download, root })`. |
| `Response.stream(items)` | A stream of frames, each `(head, data)`: a JSON object and either bytes or nothing, or a head alone. The panel reads them with `galaxia.stream` over its own connection to the platform, so no HTTP connection is held for the stream. This matters because a browser keeps only six connections to an origin. |
| `Response.events(items)` | Server-sent events, each `(name, value)`. |
| `Response.chunks(items)` | A body, piece by piece. |

TypeScript also has `Response.json(value, status)`, `Response.text(text)` and `Response.error(kind, message)`. A stream
of frames, as the backend serves it:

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

### An editor of the shared files

An app that shows a folder's files and edits them with the user and its agents doesn't need to write its own editor.
[galaxia-fileedit](https://github.com/galaxia-hq/galaxia-fileedit) is one: a library of its own, not part of Galaxia,
built on the platform's shared files (`docs`), the edit guard (`edit_guard`) and files that the platform serves
(`Response.file_at`).

Its backend, `galaxia_fileedit.FileEdit(galaxia, ...)`, is made in the app's `setup` and registers its handlers on the
`galaxia` object: its panel's requests (`edit/...`), its agents' file tools, the guard on their own edit tools, and its
mode. It serves its panel's code from the app's own origin, through its route `fileedit/...`.

An app depends on galaxia-fileedit at a pinned version, as a git URL with a tag in its `pyproject.toml` dependencies,
and its panel imports its modules from there. Galaxia's Files app and its LaTeX editor are built on it, and its README
explains how to use it.

## The panel

The panel is a web page on the app's own origin, which Galaxia shows in a frame of its own page. In this section, "the
page" means Galaxia's page, which holds the panels. Notepad's panel connects with the panel kit:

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

The panel's object has the backend's calls under the same names, in camelCase (`docs.clearZone`), with their optional
parameters in one object after the required ones. Some calls are the backend's alone, such as `panels.tell` and
`data.folder`. These are the panel's own:

- `galaxia.request(path, body?, { method, query, keepalive })`, `galaxia.stream(path, query?)` and
  `galaxia.url(path, query?)` reach its backend. See [Asking the backend](#asking-the-backend).
- `galaxia.events.on(types, fn, { channel, after })` follows events, keeping its place, and subscribes again whenever
  the panel's connection opens again (after the platform restarted, for example). It returns `{ close(), position }`.
- `galaxia.agents.tell(text, { channel, source, author, timestamp, id })` works as the backend's does.
- `galaxia.has(name)` says whether this platform serves a call here, named as the object has it (`"ui.nativePlace"`) or
  as the definition does (`"ui.native_place"`).
- `galaxia.settings.get()` and `galaxia.settings.onChange(fn)`.
- `galaxia.origin` is the platform's own origin, where what the page shows is served, such as an actor's avatar
  (`/avatars/<name>.svg`) or an app's mark (`/apps/mark/<app>.svg`).
- The page's own calls are under `galaxia.ui`:
    - `selection` (the agent in focus), `theme` and `actors`, each a stream that starts with the current value. `actors`
      gives the group's actors as the platform's list shows them, and needs capability `actors`.
    - `focus` (an attached agent's message box focused), `show` (an actor's Chat shown; needs capability
      `message_actors`), `intent`, `link` and `close`.
    - `requestFocus`, which asks the page to focus the panel's frame, since Firefox won't let a frame's own script take
      focus.
    - `spellingCheck` and `spellingLearn`, where the desktop app has spelling.
    - (1.3) `mode`, `compactHeight`, `setMode` and `popup`; (1.4) `drag`, `onDrop` and `followPress`. Each is described
      below.

A call returns a promise, which is rejected with an `Error` that carries the refusal's `kind`, or after the page has
waited 30 seconds. A stream supports `for await`, `.on(fn)` and `.close()`.

### Asking the backend

The panel asks its backend with `galaxia.request`, which names its instance and its panel, and gives back the JSON:

```js
const { notes } = await galaxia.request("count");
await galaxia.request("remind", { after: 5 });                   // a body: POST (or { method: "PUT" })
await galaxia.request("image", file);                            // a Blob, ArrayBuffer or typed array: its bytes
await galaxia.request("remind", { after: -1 }).catch((e) => e.kind);   // "invalid"; e.message, e.status
for await (const { head, data } of galaxia.stream("frames")) draw(head.n, data);   // data: a Uint8Array, or null
```

`keepalive` lets a last request outlive the page, such as a save as the panel closes.

What the panel's page loads by itself, such as an `<img src>`, a download link or a video, can't go through
`galaxia.request`. `galaxia.url(path, query?)` gives the URL of the backend's `path` for the panel's own instance:

```js
img.src = galaxia.url(`file/${encodeURIComponent(name)}`);       // its route "file/<name>"
link.href = galaxia.url("export", { dl: 1 });                    // a query of its own, by name
```

Such a request names no panel. Some pages that the backend serves need their own relative URLs to resolve under their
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
| `/_galaxia/kit.css` | The platform's theme colours (`var(--ink)`, `var(--surface)`, ...), light and dark, and a terminal's too: `--term-bg`, `--term-ink`, its 16 colours (`--ansi-black` to `--ansi-bright-white`) and its selection (`--ansi-selection`). |

These files come from the `@galaxia/kit` package, in Galaxia's own workspace, which also has a `FakeGalaxia` for a
panel's unit tests (see [Testing](#testing)).

Any other library, such as a Markdown renderer, a sanitizer or an editor, is the app's own. Bundle it in the panel's
folder, or have the backend serve it, as galaxia-fileedit does.

Esc, and keys with Ctrl or ⌘ that the panel leaves unhandled, go on to the page, as they would outside the frame. The
page draws a × over the panel's top right corner, so a bar along the panel's top should keep `var(--ag-corner)` clear
at its right end.

### Minimized

The platform minimizes an app's panel as it minimizes an agent's pane, by the same rules:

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
  backend's requests (`galaxia.request`, `stream` and `url`). It has no connection of its own, so it is never one of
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
- The backend gets the desktop app's link to the pages (`native.on_link`): their DevTools protocol, both ways.

## Capabilities

An app's `[capabilities]` say what it may do beyond its own events, tools and panel. The platform checks every call
against them, from the backend and the panel alike, and shows them to the user before installing the app.
[The capability check](app-protocol.md#the-capability-check) in the app protocol gives its exact rules.

| Capability | What it lets the app do |
|---|---|
| `context` | (1.2) Put what it says in the context of the agents that may use it: `agents.tell`, and `events.insert` of a `context_stream` or an `environment_update`. |
| `message_agents` | Message the agents attached to it, answer their questions and stop their turns, as the user does, and start an agent of its own with a message. |
| `message_actors` | Message any actor of the group (`"gatherer"` reaches its coordinator agent, started if it has none), answer one, start one that is not attached, and show one with `ui.show`. |
| `actors` | See the group's actors as the list shows them: `agents.list(all=True)`, `agents.states(all=True)`, the state of an agent that is not attached, and `ui.actors`. |
| `transcript` | Read what its attached agents say and do (`agents.transcript`). |
| `reads = [...]` | Read these event types besides its own and the context types, such as its agents' `tool_call` and `tool_output`. |
| `notify` | Send the user notifications (`notices.*`): in the platform's list, as pop-ups, and on the computer if the user allows it. |
| `docs` | Use the files shared live (`docs.*`), and serve a file under a `root` it names. |
| `edit_guard` | Refuse its agents' own edit tools on files it has open (`edits.guard`). |
| `native_view` | Keep a native web page over its panel in the desktop app (`ui.native*`, `native.on_link`). |
| `files` | Read files in its agents' folders. |
| `commands` | Run commands. |
| `processes` | (1.6) Run processes of its own under its machine's supervisor, which keep running while the app restarts. |
| `machines` | (1.6) Add and remove the machines Galaxia reaches, and reach their ports from here (`machines.*`). |
| `agent_files` | (1.6) Read and change its agents' files, wherever each agent's executor runs. |

The system tier's capabilities (`chat`, `home`, `organize`, `layout`, `config`, `manage_apps`, `notifications` and
`contributions`) are for [Galaxia's own apps](galaxias-own-apps.md) alone. Installing any other app that asks for one is
refused.

## Testing

An app is tested at three levels: unit tests against a fake Galaxia, a conformance check of its process, and tests
against a real platform and in a browser.

**The backend's unit tests** use `FakeGalaxia`, which gives `setup` an object backed by an in-memory Galaxia. The fake
checks every call as the platform does, against the app's manifest, and records what the app did:

<div class="langs" markdown>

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

```ts
import { FakeGalaxia } from "@galaxia/app/testing";
import { setup } from "./backend.ts";

const fake = await FakeGalaxia.start(setup, { folder: FOLDER }); // its app.toml: what it may call
const inst = await fake.open({ folder: FOLDER });
assert.equal(await fake.text(inst, "add", { text: "milk" }, "c1"), "kept: milk");
assert.deepEqual(fake.events("memo.added"), [{ text: "milk" }]);
await fake.attach(inst, "c1"); // its agents.onAttached told
assert.deepEqual(await fake.json(inst, "GET", "count"), [200, { notes: 1 }]);
const panel = await fake.panelOpen(inst); // its panels.onOpen: the panel's id
await fake.request(inst, "POST", "remind", { body: { after: 5 }, panel });
await fake.setSettings({ remind_after: "30" }); // its settings.onChange told
await fake.close();
```

</div>

- The fake drives every handler: `open`, `close`, `sleep`, `folded`, `attach`, `detach`, `tool`, `text`, `request`
  (with `panel=` to ask as a panel would), `json`, `guard`, `scheduled`, `takes_over`, `native`, `panel_open`,
  `panel_close`, `set_settings`, `reattach`, and (1.4) `command`.
- It answers every call, and records what the app did: the rows it stored, what it told agents, its notices, the
  messages it sent, every call, and the calls the platform would have refused.
- Give `FakeGalaxia(setup, data=..., home=...)` the folders that `setup` itself reads.
- Run Python tests from the app's folder with `python -m unittest discover -s tests`, or from anywhere after
  `pip install -e .`.

**The panel's unit tests** use the panel kit's own `FakeGalaxia`, from `@galaxia/kit/testing`: an in-memory `galaxia`
object with the panel's calls and types. See [Panel unit tests](testing-an-app.md#panel-unit-tests).

**The conformance check** runs the backend's command and checks that it speaks the protocol:

<div class="langs" markdown>

```sh
python -m galaxia_app.conformance --app . -- python -m notepad.backend
```

```sh
python -m galaxia_app.conformance --app . -- node dist/backend.mjs
```

</div>

**Against a real platform, and in a browser,** `galaxia.testing` runs the command in the app's manifest on a home of
the test's own. `HomeBase` with `Platform(apps=["."])` runs Python tests, and `python -m galaxia.testing.serve --app .`,
with Galaxia's Playwright helpers, runs browser tests in Chromium, Firefox and WebKit. Notepad's `e2e/` folder is set
up this way. [Testing an app](testing-an-app.md) describes it.

## Packaging and installing

### A Python backend

Lay the backend out as a Python package (`notepad/`), with a `pyproject.toml` that names the project, and a manifest
command that names the module (`python -m notepad.backend`). Its modules then import by their package's name, both in
its process and in its tests.

List the backend's dependencies in `pyproject.toml`, under `[project] dependencies`; a `requirements.txt` works too.
Leave `galaxia_app` out, because Galaxia gives each app its own copy.

When the app is installed, an app with dependencies gets its own environment, at `<folder>/.venv`, with `galaxia_app`,
`galaxia_interface` and the app's dependencies in it. An app laid out as a package has its folder installed in that
environment too, as `pip install -e .` would. An app with no dependencies runs on Galaxia's own Python.

### A TypeScript backend

A TypeScript backend runs as one built file. Its build bundles the program and everything it imports, `@galaxia/app`
and any other dependency, into one ES module for Node, and the manifest's command runs that file
(`command = ["node", "dist/backend.mjs"]`) on the Node found on the PATH (version 22 or newer). Memo's `build.mjs` is a
dozen lines of rolldown, and any bundler that targets Node will do.

So installing a TypeScript app installs nothing for it: no `npm install`, no install scripts and no network access. The
installed folder holds everything the backend runs on. Its `node_modules`, if it has any, are left behind, because they
belong to its build, so the app's repository, or its release, keeps the built file. A dependency that can't be
bundled, such as a native addon, is not supported yet.

For now, `@galaxia/app` is a package in Galaxia's own workspace. An app in Galaxia's repository depends on it as
`workspace:*`, and an app outside the repository builds against a checkout of Galaxia.

### Installing

- **While developing,** add the folder that holds the app to `GALAXIA_APPS_PATH`, and restart the platform.
- **To install** the app, run `galaxia apps install <folder | git URL>`, or use the Apps page in Settings. Either one
  shows what the app may do and asks first, then copies the app to `<home>/apps/<name>`, where `<home>` is Galaxia's
  home, `~/.galaxia`.

Galaxia comes with only its own apps, in its `apps/` folder: Settings, the Launcher and others. Its index lists the apps
that the Apps page in Settings offers. `galaxia apps install <name>` installs one of them by its name, and a new home
installs those marked `default` from git on its first run. Each app in the index is a repository of its own, set up as
[Testing an app](testing-an-app.md) describes, with its tests, its CI against Galaxia, and its panel's lint.

## Versions

The protocol's version is `<major>.<minor>`, currently 1.11. Within a major version, new versions only add: a call, an
optional parameter, a handler, a manifest key, or a key of an answer. The protocol's definition records the version
each call came in (`since`) and what each minor version added (`added`); see [Versions](app-protocol.md#versions) in
the app protocol.

- An app names the version it needs in its manifest (`galaxia = "1.3"`). An older platform refuses to install it, and
  says why.
- The two sides refuse each other when their major versions differ.
- Where a call is newer than the app's minimum version, check for it first. In the backend, use
  `galaxia.has("agents.interrupt")`. In the panel, use `galaxia.has("ui.requestFocus")`, with the call's camelCase
  name, or the definition's name, `ui.request_focus`.

## Other kinds of app

An app can also be, or have, one of these. Each uses the manifest, backend and panel described above, and adds keys of
its own:

| Kind | What it does |
|---|---|
| [Contributions](contributions.md) | Adds to Galaxia's own screen without a panel: a command in an actor's menu or the command palette, a badge on actors' rows, an item in the top bar. |
| [Apps outside Galaxia](apps-outside-galaxia.md) | A program you run yourself, such as a desktop app or a script, that connects to Galaxia and uses its agents. |
| [Context sources](context-sources.md) | A part that the agent layer asks before each model call, to put what it knows in the agents' context. |
| [Executors](executors.md) | Runs agents' commands and file tools on a machine. |
| [Galaxia's own apps](galaxias-own-apps.md) | The apps shipped with Galaxia, such as Chat and the Sidebar, which may draw in the screen's own places and use the system tier. |
