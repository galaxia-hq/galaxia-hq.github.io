---
title: The app protocol
---

This page specifies the `galaxia` interface, the contract between Galaxia and its apps. It is written for developers
who build an SDK in another language or a server of their own, and for app developers who want to know exactly what
their library does for them. If you are writing an app in Python, start with [Writing an app](writing-an-app.md); this page
is the reference beneath it.

The contract says what an app may ask of Galaxia and what Galaxia asks of it, how the two talk, what an app's manifest
says, and what each capability allows. It says nothing about how Galaxia runs an app.

Parts added after version 1.0 are marked with the minor version that added them, for example "(since 1.4)".

## Where the contract lives

The contract is written as data that any language can read, in the folder `galaxia/platform/protocols/` in Galaxia's
repository. Beside it are test vectors that every implementation must pass.

```text
galaxia/platform/protocols/
  definition.json          every call and handler of both tiers, the protocol's version, the error kinds
  definition.schema.json   the format of definition.json
  capabilities.json        what an app may ask in [capabilities], in the words the user is shown, and its tier
  manifest.schema.json     the format of app.toml, as JSON Schema
  contributions.json       (since 1.4) Galaxia's contribution points: what a command picked at each is given,
                           and the facts a menu's `when` there may test
  vectors/
    capabilities.json      a manifest, a call and its context -> allowed, or refused by which kind of error
    contributions.json     a `when` and a point's facts -> whether it holds, or refused; a target -> as given
    manifest.json          an app.toml -> what it says (its defaults applied), or refused at which key
    wire.json              messages and frames as they go on the wire and back; links; versions
    schedules.json         a [[schedules]] table and a time -> when it was last due, when next
```

In Python, the package `galaxia_interface` holds the codecs and checks: the wire, frames, errors, links, schedules and
events, the manifest reader (the schema's checks and the rules on this page), the capability check, and the
contribution points. `galaxia_app`, the library Python apps are written with, is built on it. `galaxia_interface` uses
only the standard library. It is installed with the SDK on its own (`pip install galaxia/sdk` from a checkout, whose
build copies the data folder into the package), or with Galaxia; either way it carries its own copy of the data.

Galaxia's platform is written in TypeScript. It reads the same data, implements the rules on this page, and passes the
same vectors.

## The definition

`definition.json` describes every call and handler. Its format is `definition.schema.json`, and its keys are:

| Key | What it holds |
|---|---|
| `protocol` | The protocol's version, `"<major>.<minor>"` (see [Versions](#versions)). |
| `added` | What each minor version added, in words. |
| `frames` | The media type of a stream of frames (see [Frames](#frames)). |
| `system_capabilities` | The system tier's capabilities: `chat` (an agent's pane), the shell's (`home`, `organize`, `layout`, `config`, `manage_apps`, `notifications`), and `contributions`. |
| `errors` | The error kinds, each with the HTTP status a panel's request is answered with (see [Errors](#errors)). |
| `calls` | The public contract's calls, each named `<part>.<what>`. |
| `handlers` | The public contract's handlers: what Galaxia asks of an app, which the app registers. |
| `system` | The system tier's calls. |

### Versions

`protocol` is `"<major>.<minor>"`. Within a major version there are only additions: a call, an optional parameter, a
handler, a key in an answer. Each minor's public contract is recorded as it was released, and Galaxia checks the
definition against every recorded minor of its major, so a minor never takes anything away.

### Calls and handlers

Each call has these fields:

| Field | Meaning |
|---|---|
| `where` | Who makes it. `both`: the backend, bound to an instance by `galaxia.at(instance)`, and the panel, bound to its own instance. `backend`: the backend only. `panel`: the panel only; these calls act on the page in front of the user (`galaxia.ui`). |
| `params` | An object whose keys are **in order**: the order a panel's positional arguments follow. A name ending in `?` is optional. Each value is a type: `string`, `integer`, `number`, `boolean`, `object`, `array`, `any`, `bytes` (raw bytes carried after the message; see [The wire](#the-wire)) or `null`. |
| `returns` | What the call returns. For a stream, the type of each item. |
| `capability` | The manifest's capability it needs, if any. |
| `stream` | Whether it is answered by a stream of items. |
| `since` | The version it came in. |
| `params_since` | The version of each parameter added after the call came in. |
| `unbound` | The call is the app's own: from its backend, it is bound to no instance. |
| `doc` | What it does. |

A handler has the same fields. Its `where` says who answers it; with `both`, the backend and each open panel are told.

The instance a call is bound to is never one of its parameters: the binding adds it.

### The system tier

The `system` key holds the calls that only Galaxia's own apps may make. These apps are called first party: they ship
with Galaxia, in its repository's `apps/` folder. The system tier is versioned with Galaxia itself and is free to
change with any change to Galaxia. It never appears in the public schema or in the public calls' types.

- Each system call is refused to any app that isn't first party, whatever its manifest asks, and it needs the system
  capability it names.
- Installing refuses a manifest that asks for a system capability, unless the app is first party.
- A system call with the same name as a public one (for example `agents.send`) is that call as a first party app makes
  it. The public call's parameters are among its own, and its `where` and `stream` are the same.
- A system call whose `where` is `panel` belongs to the page: the compositor, which lays out the page's panels,
  answers it for the panel that asks, and no backend makes it. Examples are `layout.show`, `layout.new_tab` and
  `notify.system`.

The system tier's calls, by capability:

| Capability | What it covers |
|---|---|
| `chat` | An agent's pane: `agents.*` (for any agent of the home), including moving its own executor to another machine or folder (`agents.executor`, from its pane's Details and its card in the list), and `history.*`. |
| `home` | The whole home, read (`home.read`) and followed (`home.watch`: the whole home, then its changes, by its records); the apps found and open (`apps.list`); what the user has looked at (`home.seen`). |
| `organize` | Actors started (`agents.create`, `agents.coordinator`) and saved (`agents.save`); groups, folders and tasks (`tree.*`); apps opened, started, renamed, put to sleep and closed (`apps.open` to `apps.sleep`). |
| `layout` | What the page shows (`layout.watch`, `layout.show`, `layout.close`); what it follows of a change of groups made elsewhere (`layout.follow`, used by Groups); the new tab that a `new_tab` slot's panel draws, what is typed on it, and where this browser starts things (`layout.new_tab`, `layout.set_draft`, `layout.set_start`, used by the Launcher, and the start pick by the Sidebar too); and the frame host's calls (`apps.watch`, `apps.handle`). |
| `config` | Galaxia's settings (`config.read`, `config.model`, `config.defaults`, `config.save`) and the page's look (`config.look`). |
| `manage_apps` | The app manager (`apps.catalog` to `apps.decide`); the machines added and removed by kind, as the machines service does it (`machines.create`, `machines.delete`, `machines.jobs`, `machines.answer`, `machines.details`, used by Settings' Machines); and Galaxia's own update (`update.plan`, `update.start`, `update.progress`, used by the `galaxia update` command and Settings' Update). |
| `notifications` | The platform's notes and notifications (`notify.*`). This is not the public capability `notify`, which covers an app's own `notices.*`. |
| `contributions` | Drawing other apps' contributions (see [Drawing contributions](#drawing-contributions)). |

### What is generated from the definition

Galaxia generates these from `definition.json` and checks each one so that it never drifts from the definition:

- the panel kit's TypeScript types, `galaxia.d.ts` (and `galaxia-system.d.ts` for the system tier);
- the Python SDK's calls, in `galaxia_app` (`calls.py`, and `system.py` for the system tier);
- the Node SDK's calls, for both tiers (see [Writing an app](writing-an-app.md#python-and-typescript));
- the public contract as JSON Schema, printed by `python -m galaxia_interface.schema` (add `--system` for the system
  tier).

## The wire

An app's backend talks to Galaxia over its standard input and output. A panel talks over its own WebSocket,
`/_galaxia/ws` on its app's origin. Both carry the same messages.

- **A message** is one JSON object. On a pipe it is one line, followed by `\n`. On a WebSocket it is one text frame.
- **Bytes are never base64.** A message that holds bytes says `"bytes": n`, and exactly n raw bytes follow it: on a
  pipe right after its newline, on a WebSocket as the next frame, a binary one. Each bytes value in the message stands
  in its place as `{"$bytes": [offset, length]}`, a slice of those n bytes, in the order they were written. `"bytes"`
  is the message's last key. A message whose bytes are all empty has no `"bytes"` key and nothing after it.
- **Ids** belong to the side that sends the request. The app's ids (and a panel's) are odd and Galaxia's are even, so
  an id names one request whichever side sent it.

### Messages

| Message | Meaning |
|---|---|
| `{"hello": {"protocol", "app", "library", "reattach"}}` | The app's first message. A panel's has only `protocol` and `library`. `"reattach": true` says the app accepts a reattach (see [Reattaching](#reattaching)). |
| `{"hello": {"protocol", "calls", "pid"}}` | Galaxia's answer: the calls it serves this app (system calls only to a first party app). If Galaxia refuses the app, the answer says why in `"refused"`, and the connection ends. `pid` (since 1.6) is the platform's process id. A backend run by a supervisor has the supervisor as its parent, so until a hello says it, `GALAXIA_PLATFORM_PID` in the backend's environment gives it. |
| `{"hello": {"protocol", "calls", "reattach": true}}` | Galaxia, mid-session: it has attached to the app's process again. The app answers with its hello again. |
| `{"id", "call", "args"}` | A request, in either direction: a call of the definition's, or a handler. |
| `{"reply": id, "value"}` | The request's answer. |
| `{"reply": id, "error": kind, "message"}` | The request's failure (see [Errors](#errors)). |
| `{"event": name, "args"}` | An event: told, never answered, and taken in order. |
| `{"reply": id, "stream": true}` | An answer that is a stream. Its items follow. |
| `{"stream": id, "item"}` | Each item of a stream, as it comes. Items may come from either side: the side that asked may send items on the stream too (a two-way stream, such as the desktop link), until it sends its own `end`. |
| `{"stream": id, "end": true}` | The stream's end. The answering side's end ends it for both sides. |
| `{"stream": id, "error": kind, "message"}` | The stream's failure. |
| `{"cancel": id}` | A stream (or a request) that is no longer wanted. Either side may send it. |

These examples are taken from the wire vectors: an app's hello, Galaxia's answer, a request from the app and its
answer, and a request that carries 4 bytes (on a pipe, the 4 raw bytes follow its newline).

```json
{"hello":{"protocol":"1.3","app":"notes","library":"galaxia_app 0.1.0"}}
{"hello":{"protocol":"1.3","calls":["agents.attached","notices.send"]}}
{"id":1,"call":"agents.send","args":{"channel":"c1","text":"hello"}}
{"reply":1,"value":{"channel":"c1"}}
{"id":9,"call":"docs.edit","args":{"path":"/w/a.md","root":"/w","update":{"$bytes":[0,4]}},"bytes":4}
```

### Rules of the connection

- **Versions.** Both sides must have the same major version; otherwise both refuse, each saying so. A minor version
  only adds, so a newer minor talks to an older one. The calls listed in the hello say which calls a side serves.
- **Each request is answered on its own.** A call made while another waits is answered meanwhile: for example, an app
  can ask Galaxia something while Galaxia waits for the app's answer to a tool call.
- **Events are taken in order.**
- **When the other side is gone** (its end of the connection closed, or its process dead), every call still waiting
  and every stream fails with `gone`, and every stream being answered is cancelled.

### Streams of frames on a panel's connection

A panel's connection carries its backend's streams of frames:

1. The panel calls `requests.stream` with `{path, query}`. Galaxia's hello to the panel lists this call.
2. Galaxia asks the backend's `request` handler for a GET of `path` for the panel's instance, just as a GET of
   `/api/<path>` on the app's origin would, with the panel named in `Request.panel`.
3. The backend's answer of frames (`Response.stream`) comes back as a stream of items `{head, data}`, one item per
   frame, where `data` is bytes or null.

The panel kit's `galaxia.stream` reads a stream this way rather than over an HTTP request of its own, which would hold
one of the six connections a browser keeps to the app's origin. If the backend's answer is refused (by its status: see
the table in [Errors](#errors)) or isn't a stream of frames, the call fails.

### The connection's own calls

`protocol.*` calls belong to the connection itself, and are answered whatever the app is. `protocol.echo` is a two-way
stream that sends back each item it is sent, bytes included, until either side ends it. The conformance check streams
with it.

### Reattaching

A backend's standard input and output can outlive the platform's hold on them. A supervisor's process is an example: a
dropped stream to it doesn't end it. Galaxia attaches such a backend again over a new stream, and its first message on
that stream is `{"hello": {..., "reattach": true}}`.

- Only an app whose first hello said `"reattach": true` is reattached. Any other app is restarted.
- When it is reattached, the app fails every request of its own that is still waiting (`gone`). It ends its streams in
  both directions: those it was being answered with fail with `gone`, and those it was answering are cancelled. It
  drops whatever it still had to send for the previous attachment, such as a late answer to a request of Galaxia's.
- Everything the app sends after that belongs to the new attachment, starting with its hello again. If it refuses the
  new attachment (because it is of another major version, for example), it says `refused` in that hello.
- The app keeps its handlers and its state: the process goes on, and whatever follows events subscribes again.
- Galaxia, reattaching, skips whatever comes before that hello, which is what the app sent for the previous attachment.

Both libraries, `galaxia_app` and `@galaxia/app`, do this. In tests, their fake Galaxias' `reattach()` plays the
platform's side.

### An app's process

Galaxia runs the manifest's `[backend] command` in the app's folder:

- If the command starts with `python`, Galaxia runs the Python of the app's own environment (`<folder>/.venv`), or
  else Galaxia's own Python, with the SDK's folder first on `PYTHONPATH`.
- If it starts with `node`, Galaxia runs the Node on the PATH, which runs a TypeScript app's one built file, with
  `@galaxia/app` in it.

The process's standard input and output carry the protocol, and its standard error is its log. The app speaks first,
with its hello; Galaxia answers with its own, and then either side may ask.

Its environment marks it as an app:

| Variable | Meaning |
|---|---|
| `GALAXIA_APP` | The app's name. A process started any other way is not an app, and the SDK's `connect()` refuses to run there. |
| `GALAXIA_CLOCK_BEHIND` | Where set, the seconds the app's clock is held behind the computer's (a test harness's fixed clock). |
| `GALAXIA_PLATFORM_PID` | (since 1.6) For a backend run by a supervisor, the platform's process id, until a hello says it. |

The app's child processes inherit neither the pipes nor the mark.

## Errors

A failure names its kind, a word both sides know (the definition's `errors`):

| Kind | Meaning | A panel's request is answered with |
|---|---|---|
| `refused` | Not allowed: a capability the app didn't ask for, or an agent it may not message. | 403 |
| `busy` | (since 1.2) A refusal that may pass later: an agent's terminal is busy, or a dialog is open in it. To code written before 1.2 it is a `refused`. | 409 |
| `not_found` | No such thing: an instance, a tool, or a call the other side doesn't know. | 404 |
| `gone` | The other side went away, or what was asked about ended. | 502 |
| `invalid` | Malformed: an argument is missing or of the wrong type. | 400 |

A kind not in this list (from a newer side) is still an error, and carries that kind. A panel's request that fails is
answered with `{"error": kind, "message"}` and the kind's status.

## Frames

Some answers are a stream of items over one HTTP body: a backend's `Response.stream`, read by the panel kit's
`galaxia.stream` wherever the panel's connection doesn't carry it (see
[Streams of frames on a panel's connection](#streams-of-frames-on-a-panels-connection)). The body's `Content-Type` is
the definition's `frames`, `application/vnd.galaxia.frames`. Each frame is:

```text
frame := head length (4 bytes) | data length (4 bytes; 0xFFFFFFFF: no data) | head | data
```

- Both lengths are unsigned and big-endian.
- The head is UTF-8 JSON, and is an object.
- The data is raw bytes. Empty data is data, not the absence of data.
- A reader must take the body however its bytes are cut into chunks.
- A head longer than 16 MiB is not a frame.

## Links

A link names a place in an app, such as a page of Notes or a line of a file. An agent writes it in a reply, and the
user clicks it to open that place. Its shape is:

```text
ag://<app>/<path>[?instance=<id>][#<part>]
```

- `<app>` is an app's name.
- The path's segments are %-encoded.
- `#<part>`, decoded, is the app's to read.
- `?instance=` names the instance. Without it, the page picks one. With an instance named and no path
  (`ag://<app>?instance=<id>`), the page shows that instance as it is, asking nothing of it.

Text that doesn't have this shape (another scheme, or an app name that isn't valid) is not a link to an app. For
example, `ag://files/file/Users/me/a%20b.py?instance=i7#L12` is a link to the app `files`, path
`file/Users/me/a%20b.py`, part `L12`, instance `i7`.

`ag://actors/<id>` is a link to an actor, not to an app (`actors` is no app's name). `<id>` is the actor's id or its
first characters: one segment of at least 8 word characters, with no `?instance=`. A `#<part>` is ignored.

### Link forms

An app takes the paths of the forms that its manifest's `[[links]]` lists. A form is made of segments split by `/`,
none of them empty. Each segment is one of:

- a word (letters, digits, `.`, `_`, `~` and `-`);
- a `<name>`, which matches one segment;
- as the last segment only, a `<name...>`, which matches the rest of the path.

Each `<name>` appears in a form once.

A path matches a form when each of its words is the form's word and each value is there. The values are given
decoded, and a value that is empty or holds NUL is no match.

`file/<path...>` is a file by its absolute path, with the path's first `/` left out. The form that says `paths = true`
takes a file's path that an agent writes with no app named.

To build a link, %-encode each segment of the path, keeping no characters as safe; %-encode the part; and put the
instance after `?instance=`.

## Schedules

An app's `[[schedules]]` describe work that its backend does on its own. Each gives either `at` or `every`:

| Key | Meaning |
|---|---|
| `name` | The schedule's name. |
| `at` | Times of day, `HH:MM`, on a 24-hour clock. |
| `every` | `Ns`, `Nm` or `Nh`, one minute at least, counted from midnight of each day it runs: `6h` is 00:00, 06:00, 12:00 and 18:00. |
| `days` | The first three letters of each day's name, in any case. Without it, every day. |
| `timezone` | An IANA time zone name. Without it, the computer's. |
| `catch_up` | Default `true`: a run missed while Galaxia was off or the computer was asleep runs once on waking. |

A time that a clock change skips becomes the time after it. A time that a clock change repeats is taken the first time
it comes.

The backend's `scheduled` handler is given the time the run was due. It answers when to try again, in seconds, or
nothing when it is done.

## Context types

Context types are what agents are told. Besides its own event types, any app may insert two context types, which Galaxia's
agent layer already shows to agents. Both use the agent layer's insert shape, `{type, payload, id?, text}`.

| Type | Payload | Meaning |
|---|---|---|
| `context_stream` | `stream`, `author`, `text` (each text, none empty) and `timestamp` | A message in an agent's conversation. |
| `environment_update` | `subject` (text, not empty), `what` (text), `source` (text, default `""`) and `timestamp` | Something an agent opened has changed. |

- A missing `timestamp` means now.
- A missing `text` becomes `"<author> in <stream>: <text>"` for `context_stream`, and `"<subject>: <what>"` for
  `environment_update` (just `"<subject>"` when `what` is empty).
- An event's `channel` makes it that agent's alone. Without a channel, it goes to every agent of the group.
- Inserting either type needs the capability `context` (since 1.2).

(Since 1.6.) An executor (an app with `[executor]` in its manifest) may also insert `file_touched`, with the
capability `context`. It records what each of the executor's calls read and changed, in its caller's channel (an agent
that may use the executor, attached or not), in the same shape as the records of the harness's own tools:

```text
{type, id: "file_touched:<call>:<how>:<path>", payload: {call, path, how, checked, named, detail}, properties: {call_id}}
```

## The manifest

An app's manifest is `app.toml`, and its format is `manifest.schema.json`: the tables and keys, their types, enums and
defaults. A key that isn't in the schema is refused, not skipped. An implementation reads the manifest as the schema
says and applies its defaults. When it refuses a manifest, it says where, as `<file>: <key>: <why>`, with the key
written like `tools[0].name`. [Writing an app](writing-an-app.md) walks through the manifest's keys, and the Notepad
example's `tests/apps/notepad/app.toml` in Galaxia's repository uses most of them.

Besides the schema's checks, these rules apply, which no schema can say:

- **Names.** An event type's name is `<the app's name>.<what>`. A tool's name as agents see it, `<app>_<tool>`, is 64
  characters at most.
- **Duplicates.** Names given twice are refused: tools, event types, an event's properties, pollers, link forms,
  schedules and settings.
- **Who answers a tool.** A tool that its backend answers (`handled_by = "backend"`, the default) needs a `[backend]`.
  A tool that its panel answers needs a `[panel]`.
- **Values.** `asked.pattern` is a regular expression. A link form's `<name>` comes once. `every` is one minute at
  least. `timezone` names a time zone. `replaces` never names the app itself. A setting's `default` is a value its
  type takes; for a choice, one of its `choices`.
- **Files.** The files the manifest names (`panel.entry`, `mark`, `instructions_file`, `tools_file`, and a poller's
  `file`) are in the app's folder, by a path that never leaves it, and exist. `instructions_file`'s text is the app's
  instructions. `tools_file`'s tools, a JSON list of `[[tools]]` tables, follow those listed in the manifest.
- **Defaults that depend on another key.** `label` defaults to the app's name. `on_task` defaults to `"join"` for
  access `"task"`, and to `"no"` for access `"group"`. A setting's `default` defaults to `""`, false, or a choice's
  first. The older keys are read as the new ones: `offer` (`always` as access `group`, `attached` as access `task`)
  and `agent.start` (as `agent.offered`).
- **The protocol version.** `galaxia` is the protocol version the app needs. A Galaxia of another major version, or of
  an older minor, can't run it: the app is refused at install, or found broken, with a message saying which.
- **System capabilities and slots.** `chat`, `home`, `organize`, `layout`, `config`, `manage_apps`, `notifications`
  and `contributions` are the system tier's: only a first party app may ask for one, and installing refuses any other.
  The same goes for a `[panel] slot` that is one of the screen's own places (since 1.4: anything but `panel`; see
  [Slots](#slots)).
- **Contributions (since 1.4).** Commands, badges and status items are each named once. A `[[menus]]` entry's
  `command`, and a status item's, is one of the app's `[[commands]]`, and a command is offered at one point once. A
  `when` must be a valid one (see [When expressions](#when-expressions)) and test only facts its point has.
  `[[commands]]` need a `[backend]`, because the handler runs there.
- **Context source (since 1.5).** `[context_source]`'s `entry` is a module of the app's folder. Its `outputs` need the
  capability `context`, its `texts` the capability `transcript`, and each type it `watches` must be one that its
  `reads` names.
- **Executor (since 1.6).** `[executor]` is a table with no keys. It gives the app the role of an executor, which
  serves agents' machine tools. An executor's tools are offered to no agent by name: the harnesses' translations call
  them, and the platform sends each call to the executor of the agent's task, or else to the agent's own. An executor
  may insert `file_touched` (see [Context types](#context-types)). The capabilities `processes`, `machines` and
  `agent_files` (since 1.6) appear in the manifest's JSON only where the manifest asks for them.

## Context sources

(Since 1.5.) An app's `[context_source]` is a part that Galaxia's agent layer runs, not the platform. It is a process
of its own: in Python, a subclass of `ContextSource` from `galaxia_app.context_source`, started with `run`.

- Before each model call of a group it is on that has a conversation, the source is asked `before_call(call)`. The
  call gives the group, the agent, its conversation, its folder, and `since`, when the source's answer for it was last
  stored. With `texts`, it also gives what the conversation's raw part says that is new since then. The source is
  given all of it, marked `reset`, the first time and whenever the part was rebuilt.
- The source is handed the types it `watches` as they are stored (`watched(events)`).

What the source answers is stored before the call's context is built: events of the types it `outputs`. Each event is
the group's unless it names an agent.

The agent layer waits for all its sources together, 200 ms at most:

- A source that is late is asked without waiting until it answers in time again, and its answer is stored for the next
  call.
- A source that fails is skipped.
- Three crashes in a minute turn a source off.

Through its host's connection, a source may insert events (`galaxia.events.insert`, checked as its answers are) and
read the types it watches (`galaxia.events.query`). Its wire is its own, documented in the `galaxia_app.context_source`
module: a Unix socket that the source serves, carrying lines of JSON, where each connection's first request is a
`hello` with the token its host gave it.

For now, only first party apps' context sources run. Another app's source waits until the Apps page can grant what it
asks.

## Contributions

(Since 1.4.) Contributions are what an app adds to the shared screen without a panel. The app declares them in its
manifest, and whoever owns each place draws them, as with VS Code's `contributes`.

### Commands, menus, badges and status items

**`[[commands]]`** have these keys:

| Key | Meaning |
|---|---|
| `name` | The command's name. |
| `title` | What the user reads. |
| `icon` | One of the [icons](#icons). |
| `palette` | Default `true`: the command is listed in the command palette. |

A command runs in the app's own process, by its backend's `command` handler (`galaxia.commands.handle(name, fn)`). The
handler is given only what the user picked the command on, `target`. The click is the user's consent. The command's
answer is its own. An answer that names a place in the app itself, `{"link": "ag://<app>/<path>"}`, is opened there
by whoever drew the menu, as a click on that link would open it: for example, a picker in the app's panel, on what the
command was picked on.

**`[[menus]]`** entries offer one of the app's commands `on` a contribution point that has a menu, where `when` holds.

**`[[badges]]`** have `name`, `title` and `icon`. A badge is a mark on actors' rows. Its value is set by
`badges.set(badge, channel, {value, tip})`, at most 16 characters; with no value, the badge is taken off. A badge may
be set on an agent attached to the instance or, if the app asks for `actors`, on any agent of the instance's group, so
a badge says only what the app may reach. It is kept until it is set again or the instance closes.

**`[[status]]`** items have `name`, `title`, `icon` and `command`. A status item is an item of the top bar. It is shown
once `status.set(item, {text, tip})` gives it text (at most 40 characters), and its command runs when it is pressed.
It is the app's own, not an instance's.

A contribution only adds. It never changes, hides or restyles another's; no app draws into another app's panel; and
apps define no contribution points of their own. Each contribution is shown to the user, in their words, before the
app is installed.

### Contribution points

The points are Galaxia's, and fixed (`contributions.json`). For each point, the table says who draws it, what a command
picked there is given (`{point, ...}` with that point's keys, and nothing else), and the facts that a `when` there may
test.

| Point | Drawn by | Target | Facts |
|---|---|---|---|
| `actor.row` | the Sidebar (the actor list) | `channel`, `group` | `status`, `harness`, `coordinator`, `attached` |
| `actor.pane` | Chat | `channel`, `group` | as `actor.row` |
| `task` | the Sidebar | `group`, `task` (its item, `t<n>`), `actors` (their channels) | `actors`, `apps` (how many) |
| `tab` | the compositor | `tab`, `actors` (`[{channel, group}]`), `panels` (`[{app, instance, group}]`) | `actors`, `panels` (how many) |
| `panel` | the compositor: a panel's frame | `app`, `instance`, `group` | `app`, `own` |
| `notice` | Notifications | `app`, `instance`, `notice` | `app`, `own` |
| `palette` | the compositor: every command whose `palette` is true | nothing | none |
| `status` | the compositor: the top bar | `item` | none |

What the facts mean:

- `status` is what the actor is doing, in the list's words: `idle`, `running`, `asking`, `error`, `building`,
  `background`, `finished`, `closed` or `starting`.
- `attached`: the actor is attached to an instance of the contributing app.
- `own`: the panel (or notice) is the contributing app's.

### When expressions

A `when` is a small expression over the point's facts:

```text
when   := either ("||" either)*
either := one ("&&" one)*
one    := "!" one | "(" when ")" | fact [op value]
op     := "==" | "!=" | "<" | "<=" | ">" | ">="
value  := 'text' | "text" | a number | true | false
```

- A fact is lowercase letters, digits and `_`.
- A fact alone holds when it is true, a number other than 0, or text that isn't empty.
- `==` and `!=` compare JSON values. A boolean equals only a boolean, and a fact that isn't given equals nothing, so
  `!=` holds of it.
- `<` and the other comparisons compare numbers, and are false where either side is missing.
- `""` always holds.

### Drawing contributions

Drawing contributions belongs to the system tier: it needs the capability `contributions`, which only a first party
app has.

- `contributions.watch` streams what every app found contributes (its commands, its menus, its badges with their
  values, its status items with their text), anew as it changes.
- `commands.run(app, command, target)` runs a command the user picked. It is refused unless the app offers that
  command there (in the palette, in a `[[menus]]` entry at that point, or as its status item) and `target` has the
  point's shape.

### Icons

A contribution may name one of Galaxia's icons: `bell`, `check`, `clock`, `copy`, `eye`, `file`, `flag`, `folder`,
`link`, `list`, `play`, `refresh`, `search`, `send`, `sparkle`, `star`, `tag`, `trash`, `warning`, `zap`. An icon the
page doesn't have is drawn as none.

## Slots and dragging

(Since 1.4.)

### Slots

`[panel] slot` says where an app's panel draws. Every slot but `panel` is one of the screen's own places, and only a
first party app may draw there.

| Slot | Where | How many apps |
|---|---|---|
| `panel` | The default: a panel of a task, as any app's. | Any |
| `side` | A column at the left of the screen. | One |
| `corner` | The bottom right corner, as tall as `ui.compact_height` asks (0: hidden). | One |
| `new_tab` | A new tab's page. | One |
| `overlay` | Over the whole screen while it is open, one app shown at a time. It is opened from the command palette or by the page, and closed by Esc or `ui.close`. | Any number |
| `agent` | Every agent's pane: a panel for each pane, bound to no instance. The page tells each panel its agent (`ui.pane`). | One |

For a slot that takes one app, a second app found for it is broken. An app in `side`, `corner`, `new_tab` or `overlay`
has one instance, the home's own, which the compositor opens. That instance is in no group: it is opened by
`apps.open` with `group` `""`, which only a first party app can do, and a home with no group has it too.

### Dragging

Items can be dragged between apps and the page.

- A panel starts a drag with `ui.drag(item, x, y)` while a press is held (on its pointerdown, or a move after it).
- `item` is what is dragged, `{kind, label?, ...}`: an `actor` (`{channel, group?}`), a `file` (`{path}`), a `link`
  (`{href}`), `text` (`{text}`), or the app's own kind, `<app>.<what>`.
- The page draws the item's label under the pointer; the panel's kit forwards the pointer while the press lasts.
- Where the item is let go, the page gives it either to a panel that takes drops, or to the page itself. A panel takes
  drops with its `drop` handler, `galaxia.ui.onDrop(fn)`, where `fn(item, x, y)` returns whether it took the item, and
  `x` and `y` are in the panel's own coordinates. The page shows an actor dropped on it, as a click on its row shows
  it, and opens a link or a file as a click on it would.
- The page's own drags, such as an actor's row of the list, reach a panel's `drop` the same way.
- `ui.drag` answers where the item went: `{dropped: true, on: "page" | <app>}`, or `{dropped: false}`.

A drag of the panel's own, such as a bar or a row picked up, follows its press with the kit's
`galaxia.ui.followPress(el, ev, {move, end})`. It ends the drag once, however the press ends: on its release, or with
no release heard (a cancel, the pointer's capture lost, the frame's window losing the keys, a move with no button
held, or the pointer let go over a native page of the desktop app, as the page tells the panel). `ui.drag`'s press is
followed the same way.

## Capabilities

Capabilities are what an app may ask for beyond its own events, tools and panel. `capabilities.json` lists each one,
with its tier and the words the user is shown before granting it. [Writing an app](writing-an-app.md) describes what
each public capability lets an app do.

### The capability check

Every call of the `galaxia` object is checked by one function, whichever way it came: a backend's over its connection,
or a panel's over its WebSocket or through the page. The check uses what the caller knows: the app's manifest, whether
the app is first party, the side the call came from, and the agents attached to the instance the call is bound to. It
goes in this order:

1. **No such call** in either tier: `not_found`.
2. **The tier.** The system tier's definition is used for a first party app that asks for that call's system
   capability, and the public one otherwise. A call that exists only in the system tier, and isn't this app's to
   make: `refused`.
3. **The side.** A panel's call made from the backend, or a backend's call made from the panel: `refused`.
4. **The arguments.** Each required argument must be given (`null` is not given), none may be one the call doesn't
   take (apart from the binding's `instance`), and each must be of its type (an integer is a number; `true` is no
   integer). Otherwise: `invalid`. A public call named as a system one, given the system call's own arguments by an
   app that may not make it, is `refused`, not `invalid`.
5. **The system tier's calls** are allowed, for any agent of the home.
6. **The public tier's rules**, by call:
    - `agents.send`, `agents.answer`, `agents.interrupt`: to an agent attached to the instance, `message_agents` or
      `message_actors`; to any other agent (including `"gatherer"`, its group's coordinator), `message_actors`.
    - `agents.start`: `message_agents`; with `attach = false`, `message_actors`.
    - `agents.list` and `agents.states` with `all`: `actors`. `agents.state` of an agent that isn't attached:
      `actors`.
    - `agents.transcript`: only of an attached agent, and with `transcript`.
    - `events.read` and `events.subscribe`: each type must be the app's own (`<app>.*`), a context type, one of the
      host's records of the app (`app_opened`, `app_call`, ...), or one that `reads` names.
    - `events.insert`: each event must be an object whose type is one of the app's declared `[[events]]` or a context
      type, or, for an executor (since 1.6), `file_touched`. A context type, or `file_touched`, needs `context`.
7. **The call's own capability** (the definition's `capability`): the manifest must ask for it, or the call is
   `refused`.

### First party apps

An app is first party when it is read from a folder of its own directly inside the folder where Galaxia keeps the apps
it ships (its repository's `apps/`), or, for tests, inside a folder that `GALAXIA_FIRST_PARTY_APPS` names.

### Files served

A request answered with `Response.file_at` serves a regular file, by its absolute path and with links followed, from
under the app's data folder, the instance's folder or the app's own folder. If the answer names a `root` and the app
asks for `docs`, the file may be under that root instead. Any other file is `refused`, or `not_found` if nothing is
there.

## The test vectors

The vectors are the bar that any implementation of the interface must pass, whether Galaxia's own or a server written
in another language.

| Vectors | Cases |
|---|---|
| `vectors/capabilities.json` | Each case is a manifest (`app.toml`'s data), whether the app is first party, a side, the agents attached, and a call with its arguments. The result is `allowed`, or the kind of error (`refused`, `invalid`, `not_found`). Also: installs refused for a system capability. |
| `vectors/manifest.json` | Each case is an `app.toml`. The result is `accepted`, with what it says once its defaults are applied (as the server lists it), or `refused` at a key, `by` the schema alone or by a rule that the schema lets pass. |
| `vectors/wire.json` | Messages as they go (`line`, `blob`) and are read back; frames, alone and in one stream; links read, matched and built, and forms refused; and whether two versions work together. |
| `vectors/contributions.json` | (Since 1.4.) A menu's `when` at a point, and the point's facts: whether it holds, or `refused`. A target at a point: as its handler is given it, or `invalid`. |
| `vectors/schedules.json` | A schedule and a time, each in a named time zone: when it was last due and when it is next (clock changes among the cases), and what it says for the user. |

Bytes in a vector are written `{"$base64": "..."}`. Galaxia runs the vectors against its Python (`galaxia_interface`)
and against the TypeScript core its platform reads apps with. A case is added wherever an implementation's behaviour
is decided, and it is never changed except together with the rule it pins.
