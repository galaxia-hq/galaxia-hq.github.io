---
title: Outside Galaxia
---

A Galaxia app is a program with a manifest. It connects to Galaxia, offers tools to agents, messages them, and adds
what it knows to their context. The simplest app runs outside Galaxia: a program you start yourself, such as a script,
a desktop app or a program on another machine. Any program you build can use Galaxia's agents this way, with the
context of everything else the user does in Galaxia, without running agents or managing their context itself.

This page covers writing such an app: setting it up, working with agents, and everything an app specifies.
[Inside Galaxia](inside-galaxia.md) covers what changes when the app is part of Galaxia:

- [The backend](inside-galaxia.md#the-backend): installed in Galaxia, the same program is started and kept running by
  Galaxia.
- [The panel](inside-galaxia.md#the-panel): the app shows a panel in Galaxia's page, beside the agents' conversations.

You can write the program in Python or TypeScript. Each example has a tab for each language, and the docs remember the
one you pick. This page assumes you have Galaxia installed.

## What an app is

An app has up to three parts:

| Part | What it is | When it is needed |
|---|---|---|
| The manifest, `app.toml` | What the app is, what it gives agents, and what it may do. | Always. |
| The program | The app's code, in Python or TypeScript. Outside Galaxia, you run it. Inside Galaxia, it is the app's backend, which Galaxia runs. | For anything that runs on the computer, such as its tools. An app whose panel answers all its tools needs none. |
| The panel | A web page that Galaxia shows in a task. See [Inside Galaxia: the panel](inside-galaxia.md#the-panel). | For anything the user sees in Galaxia. |

The program and the panel use the same `galaxia` object. Galaxia's app interface defines it once, as data: every call,
the wire format, the manifest's format and the capability rules, with test vectors for them.
[The app protocol](app-protocol.md) is its specification. The libraries:

- **Python:** `galaxia_app`, which with `galaxia_interface` makes up the Python SDK. It is installed with Galaxia. To
  install it on its own from a checkout of Galaxia, run `pip install galaxia/sdk`. Your program imports only
  `galaxia_app`.
- **TypeScript:** `@galaxia/app`, built on `@galaxia/protocol`. For now it is a package in Galaxia's own workspace, so
  your program builds against a checkout of Galaxia.
- **The panel:** the panel kit, which Galaxia serves to every panel. See
  [The panel library](inside-galaxia.md#the-panel-library).

### Python and TypeScript

The two SDKs have the same calls and handlers, and differ only as their languages do:

| | Python | TypeScript |
|---|---|---|
| Names | `snake_case`: `agents.on_attached`, `docs.clear_zone` | `camelCase`: `agents.onAttached`, `docs.clearZone` |
| Handlers | Decorators, such as `@galaxia.tools.handle("add")`, or plain calls | Calls: `galaxia.tools.handle("add", fn)` |
| Calls | Return their answer. Each handler runs in a thread of its own. | Return a promise. Handlers may be async. |
| Optional parameters | Keywords: `channel=channel` | One object after the required parameters: `{ channel }` |
| Refusals | Raised | Rejected |

These pages name calls and handlers in their Python form. Panel calls are named in camelCase, since the panel is a web
page.

### The example: Messenger

The example on this page is [Messenger](https://github.com/galaxia-hq/Galaxia/tree/main/examples/messenger), in
Galaxia's repository: a messaging app with a window of its own, in about 400 lines of Python and 350 of HTML, CSS and
JavaScript. It serves its own page and keeps its own messages. Connected to Galaxia, it lists the agents of its group,
sends an agent what the user writes to it, and gives agents tools to read and post messages. Its README says how to
run it.

## Setup

An app has two parts to set up: a manifest, which says what the app is, and a program, which connects to Galaxia and
registers what it answers.

### The manifest

The manifest says what the app is, what it gives agents and what it may do. Messenger's, cut down:

```toml
name = "messenger"
label = "Messenger"
version = "1"
description = "a simple messaging app in a window of its own: channels and direct messages, with your agents in them"
instances = "one"                 # one | per-folder | per-checkout | per-repository | many
access = "group"                  # task | group
galaxia = "1.7"                   # the protocol version it needs
instructions = """Messenger is the user's messaging app: a program of its own, outside Galaxia, in a window of its own.
... Answer it in Messenger with messenger_send ..."""

[capabilities]
message_actors = true             # send the user's messages on to agents of the group
actors = true                     # list the group's agents

[[tools]]                         # agents call it as messenger_send
name = "send"
description = "A message posted in Messenger, as you: in a channel, or with no channel in your direct conversation with the user."
input_schema = { type = "object", properties = { text = { type = "string" }, channel = { type = "string" } }, required = ["text"] }
```

Only `name` is required. [The manifest in full](#the-manifest-in-full) lists every key. An app installed in Galaxia
adds a `[backend]` (see [Inside Galaxia: the backend](inside-galaxia.md#the-backend)), and one with a panel adds a
`[panel]` (see [Inside Galaxia: the panel](inside-galaxia.md#the-panel)).

### The program

The program connects, registers its handlers on the `galaxia` object, and runs. Messenger's, cut down:

<div class="langs" markdown>

```python
from galaxia_app import Invalid, connect

galaxia = connect(manifest="app.toml", group="research", window={"url": "http://127.0.0.1:4719/"})

@galaxia.tools.handle("send")                  # an agent called messenger_send
def send(here, args, caller):                  # here: the instance; caller.channel: the agent's channel
    text = (args.get("text") or "").strip()
    if not text:
        raise Invalid("no text")               # the agent gets an error
    store.post(args.get("channel"), caller.channel, text)
    return "Posted."

def to_agent(channel, text):                   # the user wrote to an agent in Messenger
    here = galaxia.at(galaxia.instances.list()[0])
    here.agents.send(channel, text)            # as if the user sent it from Chat

galaxia.run()                                  # runs until galaxia.close()
```

```ts
import { connect, Invalid } from "@galaxia/app";

const galaxia = await connect({ manifest: "app.toml", group: "research", window: { url: "http://127.0.0.1:4719/" } });

galaxia.tools.handle("send", async (here, args, caller) => {
  // an agent called messenger_send; here: the instance; caller.channel: the agent's channel
  const text = String(args.text ?? "").trim();
  if (!text) throw new Invalid("no text"); // the agent gets an error
  store.post(args.channel, caller.channel, text);
  return "Posted.";
});

async function toAgent(channel: string, text: string) {
  // the user wrote to an agent in Messenger
  const [instance] = await galaxia.instances.list();
  await galaxia.at(instance).agents.send(channel, text); // as if the user sent it from Chat
}

await galaxia.run(); // runs until galaxia.close()
```

</div>

Calls to a handler that arrive before `galaxia.run()` wait for it, so register everything before you call it. In
Python, every call is safe from any thread. In TypeScript, each call is answered on its own, so your program can ask
Galaxia something while Galaxia waits for one of its tools to answer.

### Connecting

`connect()` takes each of these from an argument, else an environment variable, else a default. The first call
connects, and later calls return the same object.

| What | Argument | Else | Else |
|---|---|---|---|
| Where Galaxia is | `url` | `GALAXIA_URL` | the home's `run/address.json` (in `$GALAXIA_HOME`, else `~/.galaxia`), read again on each reconnect |
| Who the app is | `manifest`: the data, an `app.toml`, or its folder | `GALAXIA_MANIFEST` | `./app.toml` |
| Which group its instance opens in | `group` | `GALAXIA_GROUP` | the group `galaxia claude` starts in |
| Where its window is filed in the list when it first opens | `place` | `GALAXIA_PLACE` | |

An app opened per folder also passes `folder`. In Python, reading an `app.toml` needs Python 3.11. Once the program
connects, Galaxia opens its instance, as when the user opens the app, and calls its `instances.on_open` handler.

### Running on its own

- **Without Galaxia.** When no Galaxia is running, or the connection drops, the program keeps running. Its calls fail
  with `Gone` ("not connected"), and `galaxia.connected` is false. It reconnects by itself, waiting longer between
  tries, and keeps its instance, handlers and event followers. Meanwhile Messenger works as a plain messaging app and
  shows agents as unavailable.
- **While it isn't running.** Galaxia keeps its manifest, so agents still see its tools, which answer that the app
  isn't running. Settings → Apps lists the app, and removing it there makes Galaxia forget it.
- **Ending.** `galaxia.run()` returns when you call `galaxia.close()` or when Galaxia refuses the app. Until then the
  program keeps running, connected or not.
- **Processes it starts.** A process your program starts is not your app. If it calls `connect()`, that fails with a
  `GalaxiaError` of kind `not_started`, unless it gives a manifest of its own and connects as another app.

### A window of its own

If your app has its own window, such as a desktop app or a web page, pass `window=True` to `connect()`, or
`{bundle, url}` to name the window, as Messenger names its page's `url`. When the user asks to see the app, for example
by clicking one of its links, Galaxia calls your `instances.on_show` handler, which should bring the window to the
front:

<div class="langs" markdown>

```python
galaxia = connect(window=True, launch=True)

@galaxia.instances.on_show
def show(here, link):                  # link: the ag:// link the user followed, if any
    bring_window_forward(link)
```

```ts
const galaxia = await connect({ window: true, launch: true });

galaxia.instances.onShow((here, link) => {
  // link: the ag:// link the user followed, if any
  bringWindowForward(link);
});
```

</div>

With `launch=True`, Galaxia starts the program again, the way it was first started, when the user asks to see the app
while it isn't running. To start it another way, pass `launch={command, cwd, env}`.

## Interacting with agents

Agents use what the app gives them: its instructions, tools and links. The app messages agents, adds to their context,
answers what they ask, and follows what they do.

An app's own agents are the ones attached to its instance: the agents in its task, and any it attaches with
`agents.attach`. With the capabilities in [Access control](#access-control), it can also see and message any other
actor of its group, as Messenger does.

### What agents get from the app

- **Instructions.** The manifest's `instructions` tell agents what the app is, what its tools are for, and how to
  answer it.
- **Tools.** Each `[[tools]]` entry is a tool that agents call like their own, named `<app>_<tool>`. Your program
  answers it: see [Tools](#tools).
- **Links.** Each `[[links]]` entry is a form of `ag://<app>/<path>` link that agents can write in a reply, to point the
  user at a place in the app. Clicking one shows the app there. For an app with its own window, Galaxia calls
  `on_show` (see [A window of its own](#a-window-of-its-own)).
- **A call when it is attached.** Galaxia calls the `agents.on_attached` handler with an agent's channel when the agent
  is attached to the instance, so the app can tell it what it needs to know with `agents.tell`.

### Tools

`tools.handle(name)` answers one of the manifest's `[[tools]]`:

- **The answer** is text, JSON or a `ToolResult`. The agent reads `ToolResult.error(text)` as an error. In TypeScript,
  returning nothing answers "done".
- **`caller`** says who called. `caller.channel` is the calling agent's channel, or `None` for the user. `gatherer`,
  `harness` and `folder` are its group, harness and folder. A call from the panel has the panel's id in `caller.panel`.
- **The argument `instance`** is reserved by Galaxia. When an agent is attached to more than one instance of the app,
  it says which one, and `here` is that instance. Don't name an argument of your own `instance`.

A tool with `handled_by = "panel"` is answered by the panel: see
[Tools the panel answers](inside-galaxia.md#tools-the-panel-answers).

### What an app can do with agents

Make these calls on the instance's object, `here` (see [Calls](#calls)). The last column is the capability each needs.

| Call | What it does | Its answer | Needs |
|---|---|---|---|
| `agents.tell(text, channel=None)` | Adds `text` to the context of the attached agents, or of one. Starts no turn. See [Telling agents](#telling-agents). | none | `context` |
| `agents.send(channel, text)` | Sends the agent a message, as the user does from Chat. It starts the agent's turn, or waits for the current turn to end. | `{channel}`, as soon as Galaxia has the message, not the agent's reply | `message_agents`; for an actor not attached, `message_actors` |
| `agents.start(text, name=, harness=, model=, folder=, attach=True)` | Starts a new agent in the group, with `text` as its first message. `harness` is one of `agents.harnesses()`. | its channel | `message_agents`; with `attach=False`, `message_actors` |
| `agents.answer(channel, call, choice)` | Answers what the agent asks, as the user would. See [Answering what an agent asks](#answering-what-an-agent-asks). | none | as `send` |
| `agents.interrupt(channel)` | Stops the agent's turn, as Esc does. | none | as `send` |
| `agents.attach(channel)`, `agents.detach(channel)` | Attaches an agent of the group to the instance, or detaches it. | none | none |
| `agents.attached()` | The attached agents. | their channels | none |
| `agents.list(all=False)` | The attached agents, as Galaxia's list shows them: `channel`, `name`, `avatar`, `folder`, `status`, `hue`, `said` (the first line of the user's latest message to it), `last` (when it last did something), `harness` and `role`. With `all=True`, every actor of the group. | a list | with `all`, `actors` |
| `agents.state(channel)` | What the agent is doing now (below). | its state | for an agent not attached, `actors` |
| `agents.states(all=False)` | Each attached agent's state as it changes. With `all=True`, every actor's. | a stream of `{channel, state}` | with `all`, `actors` |
| `agents.transcript(channel, after=0)` | What an attached agent said and did after a given row of the group's log. | `{items: [{row_id, type, parts}]}` | `transcript` |
| `agents.harnesses()` | The harnesses an agent can be started on here, the default first. | `[{name, label}]` | none |

An agent's state is `{status, turn_over, asking, failing, stopped, name}`:

- `status` is the word Galaxia's list shows: `starting`, `running`, `asking`, `idle`, `background`, `building`,
  `finished`, `error` or `closed`.
- `turn_over` is true once its turn has ended.
- `asking` is what it is asking the user, or nothing. See [Answering what an agent asks](#answering-what-an-agent-asks).
- `failing` says what is failing, if anything. `stopped` says how its last turn was cut off, such as `"esc"`.

### How agents respond

`agents.send` and `agents.start` return as soon as Galaxia has the message. The agent replies later, in its own turn,
and the app can get the reply in one of three ways:

1. **Through one of the app's tools.** The app's instructions tell agents to reply with one of its tools, so the reply
   arrives as a call of that tool, with the agent's channel in `caller.channel`. This is the most reliable way: the
   agent decides what to send, and the app gets just that, in the shape of the tool's `input_schema`. Messenger works
   this way. Each message it sends an agent starts with `(Messenger · direct)` or `(Messenger · #<channel>)`, and its
   instructions tell agents to reply with `messenger_send` in the same channel.
2. **Through the agent's events.** An app whose capability `reads` includes `agent_message` can follow what the agent
   writes as it is stored, with `events.on` (below).
3. **Through its transcript.** `agents.transcript(channel, after=row)` reads what an attached agent said and did after
   a row. It needs capability `transcript`.

To know when the agent is done, follow `agents.states()`. The agent's `turn_over` becomes true when its turn ends, and
its `status` is `"asking"` while it waits for an answer.

<div class="langs" markdown>

```python
here.agents.send(channel, text)

@here.events.on(["agent_message"], channel=channel, after=row)   # needs reads = ["agent_message"]
def said(here, event):                        # each message it writes after `row`
    show(event["text"])

for change in here.agents.states():           # each attached agent's state, as it changes
    if change["channel"] == channel and change["state"]["turn_over"]:
        break                                 # its turn is over
```

```ts
await here.agents.send(channel, text);

here.events.on(["agent_message"], (here, event) => show(event.text), { channel, after: row }); // needs reads

for await (const change of here.agents.states()) {
  // each attached agent's state, as it changes
  if (change.channel === channel && change.state.turn_over) break; // its turn is over
}
```

</div>

### Answering what an agent asks

While an agent waits for the user, for a permission or an answer to a question, its state's `asking` says what it asks:
`{id, kind, text, options}`, with `options` as `[{id, label}]`. `agents.answer(channel, asking["id"], choice)` answers
it as the user would, with a `choice` that fits its `kind`:

| `kind` | What it asks | `choice` |
|---|---|---|
| `permission` | Permission to use a tool, or to go ahead | `{"allow": true}`, or `{"allow": false, "text": "why not"}` |
| `plan` | Approval of its plan | `{"plan": "auto"}` approves it and lets its edits go ahead without asking. `{"plan": "manual"}` approves it and asks about each edit. `{"plan": "change", "text": "what to change"}` sends it back. |
| `question` | Answers to one or more questions, each with options | `{"answers": [{"options": [0], "text": None}]}`: for each question, the indexes of the options picked, from 0, or a free-text answer in `text` |
| `menu` | A pick in a menu that its terminal shows | `{"pick": 0}`: the index of the option picked, from 0 |

Galaxia refuses a choice that doesn't fit the question.

<div class="langs" markdown>

```python
for change in here.agents.states():
    asking = change["state"]["asking"]
    if asking and asking["kind"] == "permission":
        here.agents.answer(change["channel"], asking["id"], {"allow": True})
```

```ts
for await (const { channel, state } of here.agents.states()) {
  if (state.asking?.kind === "permission") await here.agents.answer(channel, state.asking.id, { allow: true });
}
```

</div>

### Telling agents

`agents.tell` and `agents.send` both reach an agent, for different purposes:

- **`here.agents.tell(text)`** adds to what the agent knows and asks nothing of it. `text` arrives as a
  `context_stream` message in the conversation of every agent attached to the instance, or of one with `channel=`. The
  agent reads it with its next model call, and no turn starts. Optional parameters: `source`, the stream it comes from
  (by default, the app's label); `author`; `timestamp` (by default, now; an earlier time puts the message in its place
  in the conversation); and `id`, so that a message told twice, such as one fetched twice, is stored once.
- **`here.agents.send(channel, text)`** asks the agent to do something. The message comes as the user's, as from Chat,
  or as the app's own (see [Messages](#messages)), and the agent answers it in a turn. The channel `"gatherer"` reaches
  the group's coordinator agent, which is started if the group has none. Messenger sends what the user writes to an
  agent this way.

### Messages

A message the app sends its agents can say what it is, so that Chat draws it as the app's own message rather than the
user's. Declare each kind in the manifest:

```toml
[[messages]]
kind = "reminder"                 # the name agents.send uses
shape = "notice"                  # notice | yours | inline
line = "Reminder: {note}"         # {field}s filled from the message's fields
open = "ag://notepad/note/{n}"    # where a click on it goes
```

| Key | Meaning |
|---|---|
| `kind` | The message's kind, which the app names when it sends one. |
| `shape` | How Chat draws it. `"notice"`: one quiet line with the app's mark; opened, it shows the words the agent was given. `"yours"`: the user's own words, carried by the app, drawn as the user's message with `line` as its source above them. `"inline"`: never drawn in the conversation; the app draws it where it belongs. |
| `line` | The notice's line, or a `yours` message's source. Each `{field}` is filled from the message's fields as plain text, never Markdown. Empty: the words' first line, or for `yours`, the app's label. |
| `open` | Where a click on it goes: an `ag://` link, with its `{field}`s filled. Empty: nowhere. |
| `by_user` | The words are the user's own, carried by the app, so the message counts as a turn the user started. Must be true for a `yours` message. By default, false. |

Send one with `agents.send`'s `kind` and `fields`:

<div class="langs" markdown>

```python
here.agents.send(channel, "The note 'milk' is due.", kind="reminder", fields={"note": "milk", "n": "3"})
```

```ts
await here.agents.send(channel, "The note 'milk' is due.", { kind: "reminder", fields: { note: "milk", n: "3" } });
```

</div>

Galaxia refuses a kind that the manifest doesn't declare. A `context_stream` event that the app inserts can say the
same, with `said: {kind, fields}` in its payload.

### Agents' edits

An app that keeps files open, such as an editor, can stop agents from changing them under the user:

- Galaxia calls the `edits.guard` handler before an agent edits a file with its own tools. It returns why the agent
  must not edit the file now, or nothing. It needs capability `edit_guard`.
- `here.edits.check(path, caller)` asks whether an agent may change a file now, by the same guard its own edit tools
  are held to. Call it before changing a file on an agent's behalf, as in one of the app's tools, with the tool call's
  `caller`.

## The manifest in full

These tables list every key of `app.toml`, grouped by what it specifies. Only `name` is required. Galaxia refuses a key
it doesn't know, rather than skipping it.

### Who the app is

| Key | Meaning |
|---|---|
| `name` | The app's name, in lower-case letters, digits and `_`. Its tools are named `<name>_<tool>` and its events `<name>.<what>`. Required. It can't be the name of an app installed in Galaxia. |
| `label` | The name the user sees. By default, its `name`. |
| `version` | The app's own version. |
| `description` | What the app is, in a few words. |
| `mark` | An SVG file in the app's folder: the app's mark on its menu entry, on its minimized panel's bar, and on the avatar of an agent it starts. |
| `galaxia` | The protocol version the app needs, such as `"1.11"`. See [Protocol versions](#protocol-versions). |

### Where it opens

| Key | Meaning |
|---|---|
| `instances` | How many instances the app has: `one` (one for each group), `per-folder`, `per-checkout` (one for each git checkout), `per-repository` (one for each git repository, shared by its worktrees) or `many`. |
| `access` | Who may use an instance: `"task"` or `"group"`. See [Access control](#access-control). |
| `on_task` | What adding the app to an actor or a task does: `"join"` puts it in the task, with the task's agents attached; `"folder"` opens it at the actor's folder, beside the task; `"no"` doesn't add it. By default, `"join"` for `access = "task"` and `"no"` for `"group"`. |
| `[agent]` | `offered = true` lets the user open the app with an agent of its own: the menu lists it as "Messenger…", and `galaxia actors new --messenger` starts one. `name` is that agent's name, by default `"{app} · {folder}"` (the app's label and the instance's folder name). |
| `replaces` | Apps this one takes the place of. It takes over their instances, as its `takes_over` handler decides (see [Handlers](#handlers)). |
| `folded` | A sentence shown to the user when two groups are merged, saying what the app does with the merged group's instance. `{from}` and `{to}` are the two groups. |

### What agents are told and given

| Key | Meaning |
|---|---|
| `instructions` | What the app's agents are told about it. |
| `instructions_file` | A file in the app's folder holding the instructions, in place of `instructions`. |
| `[[tools]]` | A tool that agents call, named `<app>_<name>`: Messenger's `send` is `messenger_send`. `description` is what agents read about it, and `input_schema` is the JSON Schema of its arguments. `handled_by` says what answers it: `"backend"` (the default), meaning the program, or `"panel"`. See [Tools](#tools). |
| `tools_file` | More tools, written by a build step: a file in the app's folder holding a JSON list of `[[tools]]` tables. They come after the listed tools. |
| `[[links]]` | A form of `ag://<app>/<path>` link that an agent can write in a reply, such as `ag://notepad/note/3`. Clicking one opens the app there. `form` is its path: words, `<name>` for one segment, and a final `<name...>` for the rest. `about` tells agents what the link means. `paths = true`, only on the form `file/<path...>`, makes the app open file paths that agents write without naming an app. See [A window of its own](#a-window-of-its-own), and for a panel, [Intents, links and notices](inside-galaxia.md#intents-links-and-notices). |
| `[[messages]]` | The app's own messages to its agents, and how Chat draws them. See [Messages](#messages). |
| `asked` | How the list shows what an agent was asked, when the app writes the agent's messages. For a message that contains `when`, it is the first group of the regular expression `pattern`; for any other, `otherwise`. |

### What it records

| Key | Meaning |
|---|---|
| `[[events]]` | An event type of the app's own, in the group's log. `name` is `<app>.<what>`, `properties` are the properties it is looked up by, and `description` says what it holds. See [Events](#events). |

### What the user sets

| Key | Meaning |
|---|---|
| `[[settings]]` | Something the user sets for the app on the Apps page: its `name`; its `label` (by default, its name); its `type`, which is `string`, `path`, `boolean`, or `choice` with `choices`; its `default` (by default `""`, false, or the first choice); and its `description`. `from_config = "<section>.<key>"` names a key of the home's `config.toml` whose value the setting starts with, if the user has never set it. See [Settings](#settings). |

### What it may do

| Key | Meaning |
|---|---|
| `[capabilities]` | What the app may do beyond its own events and tools. See [Access control](#access-control). |

### Keys described on other pages

| Keys | Described in |
|---|---|
| `[backend]`, `[[schedules]]` | [Inside Galaxia: the backend](inside-galaxia.md#the-backend) |
| `[panel]`, `[[handles]]` | [Inside Galaxia: the panel](inside-galaxia.md#the-panel) |
| `[[commands]]`, `[[menus]]`, `[[badges]]`, `[[status]]` | [Contributions](contributions.md) |
| `[context_source]` | [Context sources](context-sources.md) |
| `[executor]` | [Executors](executors.md) |
| `[panel] slot` other than `"panel"` | [The screen's places](the-screens-apps.md#the-screens-places) |
| The system tier's capabilities | [The system tier](galaxias-own-apps.md#the-system-tier) |

### How a manifest is checked

Galaxia checks a manifest each time it reads it, and refuses one that is wrong, saying where, as in
`app.toml: tools[0].name: ...`. Besides each key's type, it checks that:

- the protocol that `galaxia` asks for is one this Galaxia runs;
- no name is given twice: tools, event types, an event's properties, link forms and settings;
- a tool's name as agents see it (`<app>_<tool>`) is at most 64 characters;
- for an app installed in Galaxia, a tool the backend answers has a `[backend]`, and one the panel answers has a
  `[panel]`;
- the files it names (`[panel] entry`, `mark`, `instructions_file`, `tools_file`) exist in the app's folder;
- `asked.pattern` is a regular expression, `replaces` doesn't name the app itself, and each setting's `default` is a
  value of its type.

## Calls and handlers

### Calls

`galaxia.at(instance)`, called `here` in the examples, has every call for that instance, each named `<part>.<what>`.
The calls are generated from the protocol's definition (in Python, `galaxia_app/calls.py`; in TypeScript,
`@galaxia/app`'s types), so your editor shows each call's parameters, types and documentation.

| Part | Calls |
|---|---|
| `agents` | `attached`, `list`, `attach`, `detach`, `state`, `states` (a stream), `send`, `answer`, `interrupt`, `transcript`, `start`, `harnesses` and `tell`. See [What an app can do with agents](#what-an-app-can-do-with-agents). |
| `events` | `read`, `subscribe` (a stream; `channel=` for one agent's events), `insert` and `on`. See [Events](#events). |
| `tools` | `call` |
| `notices` | `send` and `clear`: notifications to the user. Needs capability `notify`. |
| `instances` | `close`: ends the instance, as when the user closes it. |
| `settings` | `get` |
| `panels` | `tell` and `count`, for an app with a panel. See [Inside Galaxia: the panel](inside-galaxia.md#the-programs-side). |
| `docs` | The files shared live, edited by the user, the agents and the app together. Needs capability `docs`. See [An editor of the shared files](inside-galaxia.md#an-editor-of-the-shared-files). |
| `edits` | `check`. See [Agents' edits](#agents-edits). |
| `machines` | `port`: a port on the instance's machine, or on another, reachable from here. Needs capability `machines`. |
| `badges` | `set`. See [Contributions](contributions.md). |

The unbound `galaxia` object has what belongs to the app as a whole:

- `instances.list()`: the app's open instances, in every group;
- `data.folder()`: the app's own folder, `<home>/apps/<name>/data`;
- `data.home()`: the home's folder;
- `settings.get()` and `events.on(...)`;
- `status.set(...)`, for a [contribution](contributions.md) in the top bar;
- `machines.list()`, `machines.add(...)` and `machines.remove(...)`: the machines Galaxia reaches, with capability
  `machines`;
- `galaxia.app`, `galaxia.label`, `galaxia.connected`, and in TypeScript `galaxia.protocol`.

Calling one of an instance's calls on the unbound object fails with `Invalid`, which tells you to use
`galaxia.at(instance)`. In TypeScript, `galaxia.at(id)` with an instance's id, rather than an instance from
`instances.list()`, returns a promise of the instance.

#### Refusals

A refused call fails with `Refused`, `NotFound`, `Invalid` or `Gone`, each a `GalaxiaError` with a `kind`. `Busy` is a
`Refused` that may pass later, such as a message to an agent whose terminal is busy or has a dialog open. Retry `Busy`,
not the others:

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

These are all the handlers a program can register. Each gets `here`, the instance it is about, where there is one.

| Handler | Called as | When |
|---|---|---|
| `tools.handle(name)` | `fn(here, args, caller)`, returning the tool's answer | An agent, or the panel, calls one of the app's tools. See [Tools](#tools). |
| `agents.on_attached`, `on_detached` | `fn(here, channel)` | An agent is attached to the instance, or detached. Tell it what it needs to know. |
| `instances.on_open` | `fn(here, args)`, returning `{title?, data?}` | A new instance opens. |
| `instances.on_close`, `on_sleep` | `fn(here)` | The instance closes, or its task closes and the instance is kept but nothing runs for it. |
| `instances.on_folded` | `fn(here, was, title)` | Group `was` was merged into the instance's group. |
| `instances.on_show` | `fn(here, link)` | The user asks to see an app with a window of its own. See [A window of its own](#a-window-of-its-own). |
| `settings.on_change` | `fn(settings)` | The user changes the app's settings. See [Settings](#settings). |
| `events.on(types)` | `fn(here, event)` | An event of these types is stored, in any open instance. See [Events](#events). |
| `edits.guard` | `fn(here, path, caller)`, returning why the agent must not edit the file, or nothing | An agent is about to edit a file with its own tools. Needs capability `edit_guard`. |
| `takes_over` | `fn(instance)`, returning how much it wants the instance | An instance of an app it `replaces` is open. |
| `commands.handle(name)` | `fn(target)` | The user picks one of the app's commands. See [Contributions](contributions.md). |
| `requests.get(path)` and the other routes, `panels.on_open`, `panels.on_close` | | The app's panel asks something, or opens or closes. See [Inside Galaxia: the panel](inside-galaxia.md#the-programs-side). |
| `native.on_link` | `fn(link)` | The desktop app connects to the native pages a panel keeps. See [Native views](inside-galaxia.md#native-views). |

A handler that raises a `GalaxiaError` answers with that error's kind, and a tool's error reaches the agent as an error
result. Any other exception answers with kind `"error"`, and its traceback goes to the app's log.

## Events

An app records what it does as events in the group's log, of the types its `[[events]]` declare. `here.events.insert`
stores them, and `here.events.read` reads them back. An app may read its own types, the context types, and the types
its capability `reads` names.

Rather than polling `events.read`, follow the events:

<div class="langs" markdown>

```python
@galaxia.events.on(["messenger.posted"])
def posted(here, event):                   # every one so far, then each new one, in every open instance
    ...

follower = here.events.on(["user_message"], seen, channel=channel, after=last_row)   # for one instance
follower.close()
```

```ts
galaxia.events.on(["messenger.posted"], (here, event) => {
  // every one so far, then each new one, in every open instance
});

const follower = here.events.on(["user_message"], seen, { channel, after: lastRow }); // for one instance
follower.close();
```

</div>

Each follower keeps its place (the last row it gave) and subscribes again from there when its stream ends, as when the
program reconnects. It stops when its instance closes.

## Settings

`galaxia.settings.get()` returns `{name: value}` for each of the manifest's `[[settings]]`: the user's value, or else
its `from_config` value or its default. The Apps page shows the settings in the app's details and checks each value
against its type. When the user changes a setting, Galaxia calls the `settings.on_change` handler with all of them.

## Access control

Galaxia controls two things: which agents may use an app, and what the app may do.

**Which agents may use it.** The manifest's `access` says who may use an instance: `"task"`, the agents in its task, or
`"group"`, every agent of its group. A coordinator agent may use every instance of the groups it is over, either way.

**What it may do.** An app may always read and insert its own events and answer its own tools. Anything more needs a
capability, declared in the manifest's `[capabilities]`. Galaxia checks every call from the program and the panel
against them, and refuses a call the app may not make. [The capability check](app-protocol.md#the-capability-check) in
the app protocol gives the exact rules.

| Capability | What it lets the app do |
|---|---|
| `context` | Add to the context of the agents that may use it: `agents.tell`, and `events.insert` of a `context_stream` or `environment_update` event. |
| `message_agents` | Message the agents attached to it, answer their questions and stop their turns, as the user does, and start an agent of its own with a message. |
| `message_actors` | Message any actor of the group (`"gatherer"` reaches its coordinator agent), answer one, start one that is not attached, and show one with `ui.show`. |
| `actors` | See the group's actors as the list shows them: `agents.list(all=True)`, `agents.states(all=True)`, the state of an agent that is not attached, and `ui.actors`. |
| `transcript` | Read what its attached agents say and do (`agents.transcript`). |
| `reads = [...]` | Read these event types besides its own and the context types, such as its agents' `tool_call` and `tool_output`. |
| `notify` | Send the user notifications (`notices.*`): in the platform's list, as pop-ups, and on the computer if the user allows it. |
| `docs` | Use the files shared live (`docs.*`), and serve a file under a `root` it names. |
| `edit_guard` | Refuse its agents' own edit tools on files it has open (`edits.guard`). |
| `native_view` | Keep a native web page over its panel in the desktop app (`ui.native*`, `native.on_link`). |
| `files` | Read files in its agents' folders. |
| `commands` | Run commands. |
| `processes` | Run processes of its own under its machine's supervisor, which keep running while the app restarts. |
| `machines` | Add and remove the machines Galaxia reaches, and reach their ports from here (`machines.*`). |
| `agent_files` | Read and change its agents' files, wherever each agent's executor runs. |

For a call about an agent, the capability needed depends on whether the agent is attached to the instance: see the last
column of [What an app can do with agents](#what-an-app-can-do-with-agents).

The system tier's capabilities (`chat`, `home`, `organize`, `layout`, `config`, `manage_apps`, `notifications` and
`contributions`) are for [Galaxia's own apps](galaxias-own-apps.md) alone. Galaxia refuses any other app that asks for
one.

## Testing

`FakeGalaxia` gives your handlers an in-memory Galaxia, in the test's own process. It checks every call against the
app's manifest, as Galaxia does, and records what the app did. Keep the registrations in a function of their own,
`setup(galaxia)`, apart from `connect()`, so that a test can call it with the fake's object. Galaxia's test apps
Notepad (`tests/apps/notepad/`, Python) and Memo (`tests/apps/memo/`, TypeScript) are set up this way:

<div class="langs" markdown>

```python
import os, unittest
from galaxia_app.testing import FakeGalaxia
from notepad.backend import setup

FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the folder with its app.toml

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

const fake = await FakeGalaxia.start(setup, { folder: FOLDER }); // the folder with its app.toml
const inst = await fake.open({ folder: FOLDER });
assert.equal(await fake.text(inst, "add", { text: "milk" }, "c1"), "kept: milk");
assert.deepEqual(fake.events("memo.added"), [{ text: "milk" }]);
await fake.attach(inst, "c1"); // calls agents.onAttached
assert.deepEqual(await fake.json(inst, "GET", "count"), [200, { notes: 1 }]);
await fake.setSettings({ remind_after: "30" }); // calls settings.onChange
await fake.close();
```

</div>

- The fake drives every handler: `open`, `close`, `sleep`, `folded`, `attach`, `detach`, `tool`, `text`, `request`
  (with `panel=` to ask as a panel would), `json`, `guard`, `takes_over`, `native`, `panel_open`, `panel_close`,
  `set_settings`, `reattach` and `command`.
- It answers every call and records what the app did: the rows it stored, what it told agents, its notices, the
  messages it sent, every call, and the calls Galaxia would have refused.
- Pass `FakeGalaxia(setup, data=..., home=...)` the folders that `setup` itself reads.

[Testing an app](testing-an-app.md) covers the rest: tests against a real Galaxia, a panel's unit tests, and browser
tests.

## Protocol versions

The app protocol's current version is 1.11. Name the version your app needs in its manifest, as `galaxia = "1.11"`.
A Galaxia that speaks an older version, or another major version, refuses the app and says why.
