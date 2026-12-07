---
title: The app protocol
---

This page specifies the protocol between Galaxia and its apps. It is for developers who write an SDK in another
language or a server of their own, and for app developers who want to know exactly what their library does. To write
an app, start with [Standalone apps with Galaxia agents](standalone-apps.md); this page is the reference beneath it.

The protocol covers what an app may ask of Galaxia and what Galaxia asks of it, how the two talk, what a manifest says,
and what each capability allows.

## Where the contract lives

The protocol is written as data that any language can read, in `galaxia/platform/protocols/` in Galaxia's repository,
with test vectors that every implementation must pass:

```text
galaxia/platform/protocols/
  definition.json          every call and handler of both tiers, the protocol's version, the error kinds
  definition.schema.json   the format of definition.json
  capabilities.json        each capability, its tier, and the words the user is shown
  manifest.schema.json     the format of app.toml, as JSON Schema
  contributions.json       the contribution points: what a command picked at each is given, and the facts a
                           menu's `when` there may test
  vectors/
    capabilities.json      a manifest, a call and its context -> allowed, or the kind of error
    contributions.json     a `when` and a point's facts -> whether it holds; a target -> as given, or refused
    manifest.json          an app.toml -> what it says with its defaults applied, or the key it is refused at
    wire.json              messages and frames on the wire and back; links
    schedules.json         a [[schedules]] table and a time -> when it was last due, and when it is next
```

In Python, the package `galaxia_interface` holds the codecs and checks: the wire, frames, errors, links, schedules,
events, the manifest reader, the capability check and the contribution points. It uses only the standard library and
carries its own copy of the data. `galaxia_app`, the Python SDK, is built on it. Galaxia's platform, written in
TypeScript, reads the same data through `@galaxia/protocol` (`frontend/packages/protocol`), applies the same rules and
passes the same vectors.

## The definition

`definition.json` describes every call and handler. Its format is `definition.schema.json`:

| Key | What it holds |
|---|---|
| `protocol` | The protocol's version, `"<major>.<minor>"`. Currently `"1.11"`. |
| `frames` | The media type of a stream of frames (see [Frames](#frames)). |
| `system_capabilities` | The system tier's capabilities: `chat`, `home`, `organize`, `layout`, `config`, `manage_apps`, `notifications` and `contributions`. |
| `errors` | The error kinds, each with the HTTP status of a panel's failed request (see [Errors](#errors)). |
| `calls` | The calls, each named `<part>.<what>`. |
| `handlers` | The handlers: what Galaxia asks of an app, which the app registers. |
| `system` | The system tier's calls. |

### Calls and handlers

Each call has these fields:

| Field | Meaning |
|---|---|
| `where` | Who makes the call. `both`: the backend, bound to an instance with `galaxia.at(instance)`, and the panel, bound to its own instance. `backend`: the backend only. `panel`: the panel only; these calls act on the page in front of the user (`galaxia.ui`). |
| `params` | An object whose keys are **in order**: a panel's positional arguments follow that order. A name ending in `?` is optional. Each value is a type: `string`, `integer`, `number`, `boolean`, `object`, `array`, `any`, `null`, or `bytes` (raw bytes carried after the message; see [The wire](#the-wire)). |
| `returns` | What the call returns. For a stream, the type of each item. |
| `capability` | The capability the manifest must ask for, if any. |
| `stream` | Whether the answer is a stream of items. |
| `unbound` | The call belongs to the app as a whole: from the backend, it is bound to no instance. |
| `doc` | What the call does. |

A handler has the same fields. Its `where` says who answers it. With `both`, the backend and each open panel are told.

The instance a call is bound to is never one of its parameters: the binding adds it.

### The system tier

The `system` key holds the calls that only Galaxia's own apps, called first party, may make. Each names the system
capability it needs, and [The system tier](galaxias-own-apps.md#the-system-tier) describes what each capability
covers.

- A system call is refused to any app that isn't first party, whatever its manifest asks. Installing an app that isn't
  first party fails if its manifest asks for a system capability.
- A system call with the same name as a public one, such as `agents.send`, is that call as a first party app makes it.
  It takes the public call's parameters and more, and has the same `where` and `stream`.
- A system call whose `where` is `panel` belongs to the page. The compositor, which lays out the page's panels,
  answers it for the panel that asks, and no backend makes it. Examples are `layout.show`, `layout.new_tab` and
  `notify.system`.

### What is generated from the definition

Galaxia generates these from `definition.json`, and its tests check that they match it:

- the panel kit's TypeScript types, `galaxia.d.ts`, and `galaxia-system.d.ts` for the system tier;
- the Python SDK's calls, in `galaxia_app`'s `calls.py`, and `system.py` for the system tier;
- the TypeScript SDK's calls, for both tiers (see [Python and TypeScript](writing-an-app.md#python-and-typescript));
- the public calls as JSON Schema, printed by `python -m galaxia_interface.schema` (`--system` for the system tier).

## The wire

An installed app's backend talks to Galaxia over its standard input and output. An app that Galaxia didn't start
connects over a WebSocket, `/apps/connect` on the platform's address (see [Connecting](standalone-apps.md#connecting)).
A panel talks over its own WebSocket, `/_galaxia/ws` on its app's origin. All three carry the same messages.

- **A message** is one JSON object: on a pipe, one line ending in `\n`; on a WebSocket, one text frame.
- **Bytes are never base64.** A message that holds bytes ends with the key `"bytes": n`, and exactly n raw bytes follow
  it: on a pipe right after its newline, on a WebSocket as the next frame, a binary one. In the message, each bytes
  value is replaced by `{"$bytes": [offset, length]}`, a slice of those n bytes, in the order they were written. A
  message whose bytes are all empty has no `"bytes"` key and nothing after it.
- **Ids** belong to the side that sends the request. An app's ids (and a panel's) are odd, and Galaxia's are even, so
  an id names one request whichever side sent it.

### Messages

| Message | Meaning |
|---|---|
| `{"hello": {"protocol", "app", "library", "reattach"}}` | The app's first message. `protocol` is the version it speaks. A panel's hello has only `protocol` and `library`. `"reattach": true` says the app accepts a reattach (see [Reattaching](#reattaching)). |
| `{"hello": {"protocol", "calls", "pid"}}` | Galaxia's answer: the calls it serves this app (system calls only to a first party app) and `pid`, the platform's process id. If Galaxia refuses the app, for example for its protocol version, this hello says why in `"refused"`, and the connection ends. |
| `{"hello": {"protocol", "calls", "reattach": true}}` | Galaxia has attached to the app's process again. The app answers with its hello again. |
| `{"id", "call", "args"}` | A request, in either direction: a call, or a handler. |
| `{"reply": id, "value"}` | The answer to request `id`. |
| `{"reply": id, "error": kind, "message"}` | Request `id` failed (see [Errors](#errors)). |
| `{"event": name, "args"}` | An event. Events are never answered, and are taken in order. |
| `{"reply": id, "stream": true}` | The answer is a stream. Its items follow. |
| `{"stream": id, "item"}` | An item of the stream. The side that asked may also send items, until it sends its own `end`. This makes a two-way stream, such as the desktop app's link. |
| `{"stream": id, "end": true}` | The stream's end. The answering side's end ends it for both sides. |
| `{"stream": id, "error": kind, "message"}` | The stream failed. |
| `{"cancel": id}` | A stream or a request that is no longer wanted. Either side may send it. |

For example, an app's hello, Galaxia's answer, a request from the app and its answer, and a request that carries 4
bytes (on a pipe, the 4 raw bytes follow its newline):

```json
{"hello":{"protocol":"1.11","app":"notes","library":"galaxia_app 0.1.0"}}
{"hello":{"protocol":"1.11","calls":["agents.attached","notices.send"]}}
{"id":1,"call":"agents.send","args":{"channel":"c1","text":"hello"}}
{"reply":1,"value":{"channel":"c1"}}
{"id":9,"call":"docs.edit","args":{"path":"/w/a.md","root":"/w","update":{"$bytes":[0,4]}},"bytes":4}
```

### Rules of the connection

- **Each request is answered on its own.** A call made while another waits is answered meanwhile. For example, an app
  can ask Galaxia something while Galaxia waits for the app's answer to a tool call.
- **When the other side is gone,** because its end of the connection closed or its process died, every call still
  waiting and every stream fails with `gone`, and every stream being answered is cancelled.

### Streams of frames on a panel's connection

A panel's connection also carries its backend's streams of frames:

1. The panel calls `requests.stream` with `{path, query}`. Galaxia's hello to the panel lists this call.
2. Galaxia asks the backend's `request` handler for a GET of `path` for the panel's instance, as a GET of
   `/api/<path>` on the app's origin would, with the panel in `Request.panel`.
3. The backend's answer of frames (`Response.stream`) comes back as a stream of items `{head, data}`, one per frame,
   where `data` is bytes or null.

The panel kit's `galaxia.stream` reads streams this way, so that it doesn't hold one of the six connections a browser
keeps to the app's origin. If the backend answers with an error status (see [Errors](#errors)) or with something
other than frames, the call fails.

### The connection's own calls

`protocol.*` calls belong to the connection itself, and are answered whatever the app is. `protocol.echo` is a two-way
stream that sends back each item it gets, bytes included, until either side ends it. The
[conformance check](testing-an-app.md#the-conformance-check) uses it.

### Reattaching

A backend run by a supervisor keeps running when the platform's stream to it drops. Galaxia then attaches it again
over a new stream, whose first message is `{"hello": {..., "reattach": true}}`.

- Only an app whose first hello said `"reattach": true` is reattached. Any other app is restarted.
- When reattached, the app fails each of its own requests still waiting with `gone`. Streams it was being answered
  with fail with `gone`, and streams it was answering are cancelled. It drops anything it still had to send on the old
  attachment, such as a late answer to one of Galaxia's requests.
- Everything the app sends next belongs to the new attachment, starting with its hello. If it refuses the new
  attachment, it says `refused` in that hello.
- The app keeps its handlers and its state. Code that follows events subscribes again.
- Galaxia skips whatever arrives before that hello, since it belongs to the old attachment.

Both SDKs, `galaxia_app` and `@galaxia/app`, do this. In tests, their fake Galaxias' `reattach()` plays the platform's
side.

### An app's process

For an installed app, Galaxia runs the manifest's `[backend] command` in the app's folder:

- A command starting with `python` runs the Python of the app's own environment (`<folder>/.venv`), or else Galaxia's
  own Python, with the SDK's folder first on `PYTHONPATH`.
- A command starting with `node` runs the Node on the `PATH`. It runs a TypeScript app's single built file, which
  includes `@galaxia/app`.

The process's standard input and output carry the protocol, and its standard error is its log. The app speaks first,
with its hello. Galaxia answers with its own, and then either side may send requests.

Galaxia sets these in the process's environment:

| Variable | Meaning |
|---|---|
| `GALAXIA_APP` | The app's name. It tells the SDK's `connect()` that Galaxia started the process. Without it, `connect()` connects over a WebSocket, as a standalone app. |
| `GALAXIA_CLOCK_BEHIND` | If set, how many seconds the app's clock is held behind the computer's, for a test harness's fixed clock. |
| `GALAXIA_PLATFORM_PID` | The platform's process id, for a backend run by a supervisor, whose parent process is the supervisor rather than the platform. Galaxia's hello gives it too. |

The app's child processes inherit neither the pipes nor `GALAXIA_APP`.

## Errors

A failure names its kind, a word both sides know (the definition's `errors`):

| Kind | Meaning | Status of a panel's failed request |
|---|---|---|
| `refused` | Not allowed: a capability the app didn't ask for, or an agent it may not message. | 403 |
| `busy` | A refusal that may pass later, such as an agent's terminal being busy or a dialog open in it. | 409 |
| `not_found` | No such thing: an instance, a tool, or a call the other side doesn't know. | 404 |
| `gone` | The other side went away, or what was asked about has ended. | 502 |
| `invalid` | Malformed: an argument is missing or of the wrong type. | 400 |

A kind not in this list is still an error, and keeps its kind. A panel's failed request is answered with
`{"error": kind, "message"}` and the kind's status.

## Frames

Some answers are a stream of items over one HTTP body: a backend's `Response.stream`, which the panel kit's
`galaxia.stream` reads this way when the panel's connection doesn't carry the stream (see
[Streams of frames on a panel's connection](#streams-of-frames-on-a-panels-connection)). The body's `Content-Type` is
the definition's `frames`, `application/vnd.galaxia.frames`. Each frame is:

```text
frame := head length (4 bytes) | data length (4 bytes; 0xFFFFFFFF: no data) | head | data
```

- Both lengths are unsigned and big-endian.
- The head is a JSON object, in UTF-8.
- The data is raw bytes. Empty data is still data, not the absence of data.
- A reader must accept the body however its bytes are split into chunks.
- A head longer than 16 MiB is not a frame.

## Links

A link names a place in an app, such as a page of Notes or a line of a file. An agent writes it in a reply, and the
user clicks it to open that place:

```text
ag://<app>/<path>[?instance=<id>][#<part>]
```

- `<app>` is an app's name.
- The path's segments are %-encoded.
- `#<part>`, decoded, is for the app to read.
- `?instance=` names the instance. Without it, the page picks one. With an instance and no path
  (`ag://<app>?instance=<id>`), the page shows that instance as it is, without asking the app anything.

Text of any other shape, such as another scheme or an invalid app name, is not a link to an app. For example,
`ag://files/file/Users/me/a%20b.py?instance=i7#L12` links to the app `files`, path `file/Users/me/a%20b.py`, part
`L12`, instance `i7`.

`ag://actors/<id>` links to an actor, not to an app: no app is named `actors`. `<id>` is the actor's id or its first
characters, one segment of at least 8 word characters, with no `?instance=`. A `#<part>` is ignored.

### Link forms

An app takes the paths of the forms that its manifest's `[[links]]` lists. A form is segments separated by `/`, none
of them empty. Each segment is one of:

- a word: letters, digits, `.`, `_`, `~` and `-`;
- `<name>`, which matches one segment;
- as the last segment only, `<name...>`, which matches the rest of the path.

Each `<name>` appears in a form once.

A path matches a form when each of the form's words is in its place and each named segment has a value. Values are
given decoded, and a value that is empty or holds NUL doesn't match.

`file/<path...>` is a file by its absolute path, without the path's leading `/`. The form with `paths = true` takes a
file's path that an agent writes with no app named.

To build a link, %-encode each segment of the path, keeping no characters as safe, %-encode the part, and put the
instance after `?instance=`.

## Schedules

[Schedules](inside-galaxia.md#schedules) describes the `[[schedules]]` keys and the handler, `scheduled` in the
definition. Beyond those:

- Day names in `days` are matched in any case.
- A time that a clock change skips becomes the first time after the change. A time that a clock change repeats is
  taken the first time it comes.

## Context types

Besides its own event types, an app may insert two context types, which agents are shown. Both use the insert shape
`{type, payload, id?, text}`.

| Type | Payload | Meaning |
|---|---|---|
| `context_stream` | `stream`, `author` and `text`, each non-empty text, and `timestamp` | A message in an agent's conversation. |
| `environment_update` | `subject` (non-empty text), `what` (text), `source` (text, by default `""`) and `timestamp` | Something an agent opened has changed. |

- A missing `timestamp` means now.
- A missing `text` becomes `"<author> in <stream>: <text>"` for `context_stream`, and `"<subject>: <what>"` for
  `environment_update` (just `"<subject>"` when `what` is empty).
- An event with a `channel` goes to that agent only. Without one, it goes to every agent of the group.
- Inserting either type needs the capability `context`.

An [executor](executors.md) may also insert `file_touched` records, with the capability `context`. Each records what
one of its calls read or changed, in the channel of the agent that made the call, in the same shape as the records of
a harness's own tools:

```text
{type, id: "file_touched:<call>:<how>:<path>", payload: {call, path, how, checked, named, detail}, properties: {call_id}}
```

## The manifest

An app's manifest is `app.toml`, and its format is `manifest.schema.json`: its tables and keys, their types, allowed
values and defaults. A key that isn't in the schema is refused. An implementation reads the manifest as the schema
says and applies its defaults. When it refuses a manifest, it says where, as `<file>: <key>: <why>`, with the key
written like `tools[0].name`.

[The manifest in full](standalone-apps.md#the-manifest-in-full) lists every key, and
[How a manifest is checked](standalone-apps.md#how-a-manifest-is-checked) gives the rules that the schema can't express.
Each kind of key's own rules are on its page: [Schedules](inside-galaxia.md#schedules),
[Contributions](contributions.md#what-an-app-declares), [Context sources](context-sources.md#the-manifest),
[Executors](executors.md#the-manifest), and [Link forms](#link-forms) above. A `[panel] slot` other than `panel`, like
a system capability, is refused unless the app is first party. The Notepad example's `tests/apps/notepad/app.toml`, in
Galaxia's repository, uses most of the keys.

## Context sources

A context source doesn't speak this protocol. The agent layer starts it, and talks to it over a Unix socket that the
source serves, one JSON object per line. Each connection's first request is a `hello` with the token the host gave the
source. The `galaxia_app.context_source` module documents the rest, and [Context sources](context-sources.md) describes
how to write one.

## Contributions

[Contributions](contributions.md) describes the `[[commands]]`, `[[menus]]`, `[[badges]]` and `[[status]]` an app
declares, the contribution points, `when` expressions and icons. `contributions.json` defines the points: what a
command picked at each is given, and the facts a `when` there may test. In a `when`, a fact's name is lowercase
letters, digits and `_`.

A command runs in the backend's `command` handler (`galaxia.commands.handle(name, fn)`). Drawing contributions is the
system tier's work, with the capability `contributions`: `contributions.watch` and `commands.run` (see
[The system tier](galaxias-own-apps.md#the-system-tier)).

## Slots and dragging

[The screen's places](the-screens-apps.md#the-screens-places) lists the values of `[panel] slot`. Every slot but
`panel` is one of the screen's own places, for first party apps only. For a slot that takes one app, a second app
found for it is broken. An app in such a slot has one instance, the home's own, in no group. The compositor opens it
with `apps.open` and `group` `""`, which only a first party app can do. A home with no group has this instance too.

Dragging between panels and the page uses the panel call `ui.drag` and the panel handler `drop`.
[Dragging](inside-galaxia.md#dragging) describes both, and `galaxia.ui.followPress` for a drag inside a panel.
`followPress` ends the drag once, however the press ends: a release, a cancel, the pointer's capture lost, the frame's
window losing the keys, a move with no button held, or a release over a native page of the desktop app. `ui.drag`'s
press is followed the same way.

## Capabilities

Capabilities are what an app may ask for beyond its own events, tools and panel. `capabilities.json` lists each one,
with its tier and the words the user is shown before granting it. [Access control](standalone-apps.md#access-control)
describes what each public capability lets an app do.

### The capability check

One function checks every call of the `galaxia` object, whether it came from a backend over its connection or from a
panel over its WebSocket or through the page. It uses the app's manifest, whether the app is
[first party](galaxias-own-apps.md), the side the call came from, and the agents attached to the instance the call is
bound to. It checks, in this order:

1. **The call exists** in one of the tiers. Otherwise: `not_found`.
2. **The tier.** A first party app that asks for a call's system capability gets the system tier's definition of the
   call, and any other app gets the public one. A call that exists only in the system tier, made by an app that may
   not make it: `refused`.
3. **The side.** A panel's call made from the backend, or a backend's call made from the panel: `refused`.
4. **The arguments.** Each required argument is given (`null` counts as not given), none is one the call doesn't take
   (apart from the binding's `instance`), and each has its type (an integer is a number; `true` is not an integer).
   Otherwise: `invalid`. A public call given a system call's own arguments, by an app that may not make the system
   call, is `refused`, not `invalid`.
5. **System calls** that got this far are allowed, for any agent of the home.
6. **The public calls' own rules:**
    - `agents.send`, `agents.answer`, `agents.interrupt`: to an agent attached to the instance, `message_agents` or
      `message_actors`; to any other agent, including `"gatherer"` (its group's coordinator agent), `message_actors`.
    - `agents.start`: `message_agents`; with `attach = false`, `message_actors`.
    - `agents.list` and `agents.states` with `all`: `actors`. `agents.state` of an agent that isn't attached:
      `actors`.
    - `agents.transcript`: only of an attached agent, and with `transcript`.
    - `events.read` and `events.subscribe`: each type must be the app's own (`<app>.*`), a context type, one of
      Galaxia's records about the app (`app_opened`, `app_call`, ...), or one that `reads` names.
    - `events.insert`: each event must be an object whose type is one of the app's `[[events]]` or a context type, or
      `file_touched` for an executor. A context type or `file_touched` needs `context`.
7. **The call's own capability** (the definition's `capability`) must be in the manifest. Otherwise: `refused`.

### Files served

[What Galaxia does for it](inside-galaxia.md#what-galaxia-does-for-it) lists the folders that a `Response.file_at`
answer may serve a file from. The file is named by its absolute path, links in the path are followed, and it must be
a regular file. Any other file is `refused`, and a path with nothing there is `not_found`.

## The test vectors

Every implementation of the protocol, Galaxia's own or a server written in another language, must pass the vectors.

| Vectors | Cases |
|---|---|
| `vectors/capabilities.json` | A manifest (`app.toml`'s data), whether the app is first party, a side, the agents attached, and a call with its arguments. The result is `allowed`, or the kind of error (`refused`, `invalid`, `not_found`). Also: installs refused for a system capability. |
| `vectors/manifest.json` | An `app.toml`. The result is `accepted`, with what it says once defaults are applied, or `refused` at a key, either by the schema or by a rule that the schema lets pass. |
| `vectors/wire.json` | Messages as they are written (`line`, `blob`) and read back; frames, alone and in one stream; links read, matched and built, and forms refused. |
| `vectors/contributions.json` | A menu's `when` and a point's facts: whether it holds, or `refused`. A target at a point: as its handler gets it, or `invalid`. |
| `vectors/schedules.json` | A schedule and a time, each in a named time zone: when it was last due and when it is next (clock changes included), and how it is described to the user. |

Bytes in a vector are written `{"$base64": "..."}`. Galaxia runs the vectors against its Python (`galaxia_interface`)
and its TypeScript (`@galaxia/protocol`). A case is added wherever an implementation's behavior is decided, and is
changed only together with the rule it pins.
