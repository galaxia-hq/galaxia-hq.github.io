---
title: Outside Galaxia
---

A Galaxia app is a program with a manifest. It connects to Galaxia, its tools are offered to agents, and it can message
those agents and put what it knows in their context. The simplest app runs outside Galaxia: a program you start
yourself, such as a script, a desktop app or a program on another machine, which connects to the Galaxia it finds. So
any program you build can use Galaxia's agents, with the context of everything else the user does in Galaxia, without
running agents or managing their context itself.

This page covers writing such an app: setting it up, how it works with agents, and then everything an app specifies.
Two more pages cover what an app gains inside Galaxia, and only that:

- [Inside Galaxia: the backend](inside-the-backend.md): installed in Galaxia, the same program is started and kept
  running by Galaxia.
- [Inside Galaxia: the panel](inside-the-panel.md): the app shows a panel in Galaxia's own page, beside the agents'
  conversations.

The program can be written in Python or in TypeScript, and each example has a tab for each; the language you pick is
kept across the docs. This page is for developers who have Galaxia installed.

## What an app is

An app has up to three parts:

| Part | What it is | When it is needed |
|---|---|---|
| The manifest, `app.toml` | What the app is, what it gives agents, and what it may do. | Always. |
| The program | The app's code, in Python or TypeScript. Outside Galaxia it is a program you run; inside Galaxia it is the app's backend, which Galaxia runs. | For anything that runs on the computer, such as tools and schedules. An app whose tools its panel answers needs none. |
| The panel | A web page that Galaxia shows in a task. See [Inside Galaxia: the panel](inside-the-panel.md). | For anything the user sees in Galaxia. |

The program and the panel use the same `galaxia` object, at protocol version 1.11. That object is defined once, as
data, by Galaxia's app interface: every call, the wire format, the manifest's format, the capability rules, and test
vectors for them. [The app protocol](app-protocol.md) is its specification. The libraries are built on it:

- **Python:** `galaxia_app`, built on `galaxia_interface`. Together they are the Python SDK, which is installed with
  Galaxia. You can also install it on its own from a checkout of Galaxia, with `pip install galaxia/sdk`. A program
  imports only `galaxia_app`.
- **TypeScript:** `@galaxia/app`, built on the protocol's core, `@galaxia/protocol`. For now it is a package in
  Galaxia's own workspace, so a program builds against a checkout of Galaxia.
- **The panel:** the panel kit, which Galaxia serves to every panel. See
  [The panel library](inside-the-panel.md#the-panel-library).

Features marked (1.3), (1.4) and so on came in that version of the protocol. See [Protocol versions](#protocol-versions) for how
to use a feature newer than the version your app asks for.

### Python and TypeScript

The two SDKs have the same calls and the same handlers. They differ only as their languages do:

| | Python | TypeScript |
|---|---|---|
| Names | `snake_case`: `agents.on_attached`, `docs.clear_zone` | `camelCase`: `agents.onAttached`, `docs.clearZone` |
| Handlers | Decorators, such as `@galaxia.tools.handle("add")`, or plain calls | Calls: `galaxia.tools.handle("add", fn)` |
| Calls | Return their answer. Each handler runs in a thread of its own. | Return a promise. Handlers may be async. |
| Optional parameters | Keywords: `channel=channel` | One object after the required parameters: `{ channel }` |
| Refusals | Raised | Rejected |

These pages name calls and handlers in their Python form. The panel is a web page, so its calls are named in camelCase.

### The example: Messenger

The example on this page is [Messenger](https://github.com/galaxia-hq/Galaxia/tree/main/examples/messenger), in
Galaxia's repository: a messaging app with a window of its own, about 400 lines of Python and 350 of page. It serves its
own page and keeps its own messages. Connected to Galaxia, it lists the agents of its group, sends an agent what the
user writes to it, and gives agents tools to read and post in it. Its README says how to run it.

## Setup

An app has two parts to set up: a manifest, which says what the app is, and a program, which connects to Galaxia and
registers what it answers.

### The manifest

The manifest says what the app is, what it gives agents and what it may do. Messenger's:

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
message_actors = true             # the user's message to an agent of the group, sent to it
actors = true                     # the group's agents, for its list of direct conversations

[[tools]]                         # a tool agents call: messenger_send
name = "send"
description = "A message posted in Messenger, as you: in a channel, or with no channel in your direct conversation with the user."
input_schema = { type = "object", properties = { text = { type = "string" }, channel = { type = "string" } }, required = ["text"] }
```

Only `name` is required. [The manifest in full](#the-manifest-in-full) lists every key. An app installed in Galaxia
adds a `[backend]` (see [Inside Galaxia: the backend](inside-the-backend.md)), and one with a panel adds a `[panel]`
(see [Inside Galaxia: the panel](inside-the-panel.md)).

### The program

The program connects, registers what it answers on the `galaxia` object, and runs. Messenger's connection, cut down:

<div class="langs" markdown>

```python
from galaxia_app import Invalid, connect

galaxia = connect(manifest="app.toml", group="research", window={"url": "http://127.0.0.1:4719/"})

@galaxia.tools.handle("send")                  # an agent's messenger_send
def send(here, args, caller):                  # here: its instance; caller.channel: the calling agent
    text = (args.get("text") or "").strip()
    if not text:
        raise Invalid("no text")               # the agent gets an error
    store.post(args.get("channel"), caller.channel, text)
    return "Posted."

def to_agent(channel, text):                   # the user wrote to an agent in Messenger's own page
    here = galaxia.at(galaxia.instances.list()[0])
    here.agents.send(channel, text)            # as the user would, from Chat

galaxia.run()                                  # until galaxia.close(); Messenger runs it in a thread of its own
```

```ts
import { connect, Invalid } from "@galaxia/app";

const galaxia = await connect({ manifest: "app.toml", group: "research", window: { url: "http://127.0.0.1:4719/" } });

galaxia.tools.handle("send", async (here, args, caller) => {
  // an agent's messenger_send; here: its instance; caller.channel: the calling agent
  const text = String(args.text ?? "").trim();
  if (!text) throw new Invalid("no text"); // the agent gets an error
  store.post(args.channel, caller.channel, text);
  return "Posted.";
});

async function toAgent(channel: string, text: string) {
  // the user wrote to an agent in Messenger's own page
  const [instance] = await galaxia.instances.list();
  await galaxia.at(instance).agents.send(channel, text); // as the user would, from Chat
}

await galaxia.run(); // until galaxia.close()
```

</div>

A call to a handler that arrives before `galaxia.run()` waits for it, so everything registered before it is in place
first. In Python, each handler runs in a thread of its own, and every call is safe from any thread. In TypeScript,
handlers may be async, and each call is answered on its own, so the program can ask Galaxia something while Galaxia
waits for its tool's answer.

### Connecting

`connect()` finds out where Galaxia is and who the app is, each from an argument, else an environment variable, else a
default. The first call says hello to Galaxia, and every later one gives the same object.

| What | Argument | Else | Else |
|---|---|---|---|
| Where Galaxia is | `url` | `GALAXIA_URL` | the home's `run/address.json` (in `$GALAXIA_HOME`, else `~/.galaxia`), read again each time it connects |
| Who the app is | `manifest`: the data, an `app.toml`, or its folder | `GALAXIA_MANIFEST` | `./app.toml` |
| Which group its instance opens in | `group` | `GALAXIA_GROUP` | the group `galaxia claude` starts in |
| Where its window is filed in the list, as it first opens | `place` | `GALAXIA_PLACE` | |

An app opened per folder also gives its `folder`. Reading an `app.toml` in Python needs Python 3.11. When the program
connects, Galaxia opens its instance, as the user opening the app would, and calls its `instances.on_open` handler.

### Running on its own

- **Without Galaxia,** with no Galaxia running or its connection lost, the program goes on. Its calls fail with `Gone`
  ("not connected"), `galaxia.connected` says so, and it connects again by itself, waiting longer each time, with its
  instance, its handlers and its event followers kept. Messenger works as a plain messaging app meanwhile, and lists
  agents as unavailable.
- **Its tools while it isn't running:** Galaxia keeps its manifest, so its tools are still offered to agents, and answer
  that it isn't running. Settings → Apps lists it, and removing it there makes Galaxia forget it.
- **Ending:** `galaxia.run()` returns once you call `galaxia.close()`, or once Galaxia refuses the app. Until then the
  program runs on, connected or not.
- **Files:** a file it answers with (`Response.file_at`) is sent as its bytes, since Galaxia may be on another machine.
- **Its own processes:** a process that the program starts is not an app. Its `connect()` fails with a `GalaxiaError`
  of kind `not_started`.

### A window of its own

(1.8) An app with a window of its own, such as a desktop app or Messenger's page, says so when it connects
(`window=True`, or `{bundle, url}`), and brings the window forward when the user asks to see it, as by clicking one of
its links:

<div class="langs" markdown>

```python
galaxia = connect(window=True, launch=True)

@galaxia.instances.on_show
def show(here, link):                  # the user asked to see it, at the ag:// link they followed, if any
    bring_window_forward(link)
```

```ts
const galaxia = await connect({ window: true, launch: true });

galaxia.instances.onShow((here, link) => {
  // the user asked to see it, at the ag:// link they followed, if any
  bringWindowForward(link);
});
```

</div>

With `launch`, Galaxia can start the program again, the way it was started, when the user asks to see it while it isn't
running. `launch` can also be `{command, cwd, env}`.

## Interacting with agents

An app and its agents work in both directions. Agents use what the app gives them: its instructions, its tools and its
links. The app messages agents, puts what it knows in their context, answers what they ask, and follows what they do.

An app's own agents are the ones attached to its instance: the agents in its task, and any it attaches with
`agents.attach`. With the capabilities that [Access control](#access-control) describes, it can also see and message
any other actor of its group, as Messenger does.

### What agents get from the app

- **Instructions.** The manifest's `instructions` are what its agents are told about the app: what it is, what its
  tools are for, and how to answer it.
- **Tools.** Each of the manifest's `[[tools]]` is a tool that agents call as they call their own, named
  `<app>_<tool>`. The program answers it: see [Tools](#tools).
- **Links.** The manifest's `[[links]]` are forms of `ag://<app>/<path>` link that agents can write in a reply, to
  point the user at a place in the app. A click on one shows the app there; an app with a window of its own is asked to
  bring it forward (see [A window of its own](#a-window-of-its-own)).
- **Word when it is attached.** The `agents.on_attached` handler is called with an agent's channel when the agent is
  attached to the instance, so the app can tell it what it needs to know, with `agents.tell`.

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
[Tools the panel answers](inside-the-panel.md#tools-the-panel-answers).

### What an app can do with agents

These calls are made on the instance's object, `here` (see [Calls](#calls)). Each needs the capability that its last
column names.

| Call | What it does | Its answer | Needs |
|---|---|---|---|
| `agents.tell(text, channel=None)` | Puts `text` in the context of the attached agents, or of one. It starts no turn: the agent reads it with its next model call. See [Telling agents](#telling-agents). | none | `context` |
| `agents.send(channel, text)` | Sends the agent a message, as the user does from Chat. The message starts the agent's turn, or waits for the end of the turn under way. | `{channel}`, as soon as Galaxia has the message: not the agent's reply | `message_agents`, or for an actor not attached, `message_actors` |
| `agents.start(text, name=, harness=, model=, folder=, attach=True)` | Starts a new agent of the group, with `text` as its first message. `harness` is one that `agents.harnesses()` names. | its channel | `message_agents`, or with `attach=False`, `message_actors` |
| `agents.answer(channel, call, choice)` | Answers what the agent asks, as the user would. See [Answering what an agent asks](#answering-what-an-agent-asks). | none | as `send` |
| `agents.interrupt(channel)` | Stops the agent's turn, as Esc does. | none | as `send` |
| `agents.attach(channel)`, `agents.detach(channel)` | Attaches an agent of the group to the instance, or detaches it. | none | none |
| `agents.attached()` | The attached agents. | their channels | none |
| `agents.list(all=False)` | The attached agents, as Galaxia's list shows them: `channel`, `name`, `avatar`, `folder`, `status`, `hue`, `said` (the first line of the user's latest message to it), `last` (when it last did something), `harness` and `role`. With `all=True`, every actor of the group. | a list | with `all`, `actors` |
| `agents.state(channel)` | What the agent is doing now (below). | its state | for an agent not attached, `actors` |
| `agents.states(all=False)` | Each attached agent's state as it changes; with `all=True`, every actor's. | a stream of `{channel, state}` | with `all`, `actors` |
| `agents.transcript(channel, after=0)` | What an attached agent said and did after a row of the group's log. | `{items: [{row_id, type, parts}]}` | `transcript` |
| `agents.harnesses()` | The harnesses an agent can be started on here, the default first. | `[{name, label}]` | none |

An agent's state is `{status, turn_over, asking, failing, stopped, name}`:

- `status` is the word Galaxia's list shows: `starting`, `running`, `asking`, `idle`, `background`, `building`,
  `finished`, `error` or `closed`.
- `turn_over` is true once its turn has ended.
- `asking` is what it is asking the user, or nothing. See [Answering what an agent asks](#answering-what-an-agent-asks).
- `failing` says what is failing, if anything, and `stopped` how its last turn was cut off, such as `"esc"`.

### How agents respond

`agents.send` and `agents.start` answer as soon as Galaxia has the message. The agent answers later, in a turn of its
own, and the app gets that answer in one of three ways:

1. **Through one of the app's tools.** The app's instructions tell agents to answer with one of its tools, so the answer
   arrives as a call of that tool, with the agent's channel in `caller.channel`. This is the surest way: the agent
   decides what to send back, and the app gets just that, in the form the tool's `input_schema` asks for. Messenger
   works this way. Each message it sends an agent starts with `(Messenger · direct)` or `(Messenger · #<channel>)`, and
   its instructions tell agents to answer such a message with `messenger_send`, in the same channel.
2. **Through the agent's events.** An app whose capability `reads` names `agent_message` can follow what the agent
   writes, as it is stored, with `events.on` (below).
3. **Through its transcript.** `agents.transcript(channel, after=row)` reads what an attached agent said and did after a
   row, with capability `transcript`.

To know when the agent is done, follow `agents.states()`: the agent's `turn_over` becomes true when its turn ends, and
its `status` is `"asking"` while it waits for an answer.

<div class="langs" markdown>

```python
here.agents.send(channel, text)

@here.events.on(["agent_message"], channel=channel, after=row)   # needs reads = ["agent_message"]
def said(here, event):                        # each message it writes after row `row`, as it is stored
    show(event["text"])

for change in here.agents.states():           # each attached agent's state, as it changes
    if change["channel"] == channel and change["state"]["turn_over"]:
        break                                 # its turn is over
```

```ts
await here.agents.send(channel, text);

here.events.on(["agent_message"], (here, event) => show(event.text), { channel, after: row }); // reads

for await (const change of here.agents.states()) {
  // each attached agent's state, as it changes
  if (change.channel === channel && change.state.turn_over) break; // its turn is over
}
```

</div>

### Answering what an agent asks

While an agent waits for the user, for a permission or an answer to its question, its state's `asking` says what it
asks: `{id, kind, text, options}`, with `options` as `[{id, label}]`. `agents.answer(channel, asking["id"], choice)`
answers it as the user would, with a `choice` that fits its `kind`:

| `kind` | What it asks | `choice` |
|---|---|---|
| `permission` | Leave to use a tool, or to go ahead | `{"allow": true}`, or `{"allow": false, "text": "why not"}` |
| `plan` | Approval of its plan | `{"plan": "auto"}` approves it, its edits then made without asking; `{"plan": "manual"}` approves it, each edit asked; `{"plan": "change", "text": "what to change"}` sends it back |
| `question` | Answers to one or more questions, each with options | `{"answers": [{"options": [0], "text": None}]}`: for each question, the places of the options picked, from 0, or an answer in its own words, in `text` |
| `menu` | A pick in a menu that its terminal shows | `{"pick": 0}`: the place of the option picked, from 0 |

A choice that doesn't fit what the agent asks is refused.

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

`agents.tell` and `agents.send` both reach an agent, for different ends:

- **`here.agents.tell(text)`** adds to what the agent knows, and asks nothing of it. `text` arrives as a
  `context_stream` message in the conversation of every agent attached to the instance, or of one with `channel=`, and
  the agent reads it with its next model call; no turn starts. Its other parameters are optional: `source`, the stream
  it comes from (by default, the app's label); `author`; `timestamp` (by default, now; giving a message its own time
  puts it in its place); and `id`, so that a message told again (one fetched twice, for example) is stored only once.
- **`here.agents.send(channel, text)`** asks the agent to do something. The message comes as the user's, as from Chat,
  or as the app's own (see [Messages](#messages)), and the agent answers it in a turn. The channel `"gatherer"` reaches
  the group's coordinator agent, started if it has none. Messenger sends what the user writes to an agent this way.

Anything an app puts in agents' context needs capability `context`. That covers `tell`, and `events.insert` of a
`context_stream` or an `environment_update` event.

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

### Agents' edits

An app that keeps files open, such as an editor, can keep agents from changing them under the user:

- The `edits.guard` handler is asked before an agent edits a file with its own tools. It returns why the agent must not
  edit the file now, or nothing. It needs capability `edit_guard`.
- (1.6) `here.edits.check(path, caller)` asks whether an agent may change a file now, by the same guard that its own
  edit tools are held to. Ask it before changing a file for an agent, as from one of the app's tools, with the tool
  call's `caller`.

## The manifest in full

These tables list every key of `app.toml`, by what it specifies. Only `name` is required. A key that the manifest's format
doesn't have is refused, not skipped.

### Who the app is

| Key | Meaning |
|---|---|
| `name` | The app's name, in lower case letters, digits and `_`. Its tools are named `<name>_<tool>`, and its events `<name>.<what>`. Required. It can't be the name of an app installed in Galaxia. |
| `label` | The name the user sees. By default, its `name`. |
| `version` | The app's own version. |
| `description` | What the app is, in a few words. |
| `mark` | An SVG file in the app's folder: the app's mark on its menu entry, on the bar of its minimized panel, and on the avatar of an agent it starts. |
| `galaxia` | The protocol version the app needs, such as `"1.7"`. A Galaxia of another major version, or of an older minor one, refuses it, and says why. See [Protocol versions](#protocol-versions). |

### Where it opens

| Key | Meaning |
|---|---|
| `instances` | How many instances the app has: `one` (one for each group), `per-folder`, `per-checkout` (one for each git checkout), `per-repository` (one for each git repository, which its worktrees share) or `many`. |
| `access` | Who may use an instance: `"task"` for the agents in its task, or `"group"` for every agent in the group. A coordinator agent may use every instance of the groups it is over, either way. |
| `on_task` | What adding the app to an actor or a task does: `"join"` puts it in the task with its agents attached, `"folder"` opens it at the actor's folder, beside the task, and `"no"` doesn't add it. By default, `"join"` for `access = "task"` and `"no"` for `"group"`. |
| `[agent]` | `offered = true` lets the user open the app with an agent of its own. The menu lists it as "Messenger…", and `galaxia actors new --messenger` starts one. `name` is that agent's name, by default `"{app} · {folder}"`: the app's label, and the name of the instance's folder. |
| `replaces` | Apps this one takes the place of. Their instances are taken over by this app, as its `takes_over` handler says (see [Handlers](#handlers)). |
| `folded` | One sentence the user reads when two groups are merged, saying what the app does with the merged group's instance. `{from}` and `{to}` are the two groups. |

### What agents are told and given

| Key | Meaning |
|---|---|
| `instructions` | What the app's agents are told about it. |
| `instructions_file` | The instructions in a file of the app's folder, in place of `instructions`. |
| `[[tools]]` | A tool that agents call, named `<app>_<name>`: Messenger's `send` is `messenger_send`. `description` is what agents read about it, and `input_schema` is the JSON Schema of its arguments. `handled_by` says what answers it: `"backend"`, the default, meaning the program, or `"panel"`. See [Tools](#tools). |
| `tools_file` | More tools, written by a build: a JSON list of `[[tools]]` tables, in a file of the app's folder. They come after the tools listed. |
| `[[links]]` | A form of `ag://<app>/<path>` link that an agent can write in a reply, such as `ag://notepad/note/3`. A click on one opens the app there. `form` is its path: words, `<name>` for one segment, and a last `<name...>` for the rest of the path. `about` tells agents what the link means. `paths = true`, on the form `file/<path...>` alone, makes the app open a file's path that an agent writes with no app named. See [A window of its own](#a-window-of-its-own), and for a panel, [Intents, links and notices](inside-the-panel.md#intents-links-and-notices). |
| `[[messages]]` | (1.10) The app's own messages to its agents, and how Chat draws them. See [Messages](#messages). |
| `asked` | How the list shows what an agent was asked, when the app writes the agent's messages. In a message that holds `when`, it is the first group of `pattern`, a regular expression; in any other, it is `otherwise`. |

### What it records

| Key | Meaning |
|---|---|
| `[[events]]` | An event type of the app's own, in the group's log. `name` is `<app>.<what>`, `properties` are the properties it is looked up by, and `description` says what it holds. See [Events](#events). |

### What runs on its own

| Key | Meaning |
|---|---|
| `[[schedules]]` | Work the program does on its own, at set times. See [Schedules](#schedules). |

### What the user sets

| Key | Meaning |
|---|---|
| `[[settings]]` | Something the user sets for the app on the Apps page: its `name`; its `label` (by default, its name); its `type`, which is `string`, `path`, `boolean`, or `choice` with `choices`; its `default` (by default `""`, false, or a choice's first); and its `description`. `from_config = "<section>.<key>"` is a key of the home's `config.toml` whose value the setting takes the first time, when the user has never set it, so an app that moves a setting out of `config.toml` keeps the user's value. See [Settings](#settings). |

### What it may do

| Key | Meaning |
|---|---|
| `[capabilities]` | What the app may do beyond its own events and tools. See [Access control](#access-control). |

### Keys described on other pages

| Keys | Described in |
|---|---|
| `[backend]` | [Inside Galaxia: the backend](inside-the-backend.md) |
| `[panel]`, `[[handles]]` | [Inside Galaxia: the panel](inside-the-panel.md) |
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

Galaxia checks a manifest each time it reads it. It refuses one that is wrong, saying where, as in
`app.toml: tools[0].name: ...`. Besides each key's type, it checks that:

- the protocol that `galaxia` asks for is one this Galaxia can run. This is checked before anything else, so an app
  that needs a newer Galaxia is refused for that reason, and not for a key only the newer protocol knows;
- no name is given twice: tools, event types, an event's properties, link forms, schedules and settings;
- a tool's name, as agents see it (`<app>_<tool>`), is 64 characters at most;
- a tool that the backend answers has a `[backend]`, and one that the panel answers has a `[panel]`, for an app
  installed in Galaxia;
- the files it names (`[panel] entry`, `mark`, `instructions_file`, `tools_file`) are in the app's folder, and exist;
- `asked.pattern` is a regular expression, a schedule's `every` is one minute at least and its `timezone` a time zone,
  `replaces` doesn't name the app itself, and a setting's `default` is a value of its type.

## Calls and handlers

### Calls

`galaxia.at(instance)`, called `here` in the examples, has every call of the definition for that instance. Each call is
named `<part>.<what>`. The calls are generated from the definition (Python's in `galaxia_app/calls.py`, TypeScript's
as `@galaxia/app`'s types), so your editor shows each call's parameters, types and documentation.

| Part | Calls |
|---|---|
| `agents` | `attached`, `list`, `attach`, `detach`, `state`, `states` (a stream), `send`, `answer`, `interrupt`, `transcript`, `start` and `harnesses`; and `tell`. See [What an app can do with agents](#what-an-app-can-do-with-agents). |
| `events` | `read`, `subscribe` (a stream; `channel=` for one agent's events) and `insert`; and `on` (see [Events](#events)) |
| `tools` | `call` |
| `notices` | `send` and `clear`: notifications to the user. Needs capability `notify`. |
| `instances` | (1.3) `close`: the app ends the instance itself, as when the user closes one |
| `settings` | `get` |
| `panels` | `tell` and `count`, for an app with a panel. See [Inside Galaxia: the panel](inside-the-panel.md#the-programs-side). |
| `docs` | The files shared live, edited by the user, the agents and the app together. Needs capability `docs`. See [An editor of the shared files](inside-the-panel.md#an-editor-of-the-shared-files). |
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
- `galaxia.app`, `galaxia.label`, `galaxia.connected`, and in TypeScript `galaxia.protocol`;
- `galaxia.has("<call>")`, which says whether this Galaxia serves a call.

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

These are all the handlers a program can register. Each is given `here`, the instance it is about, where there is one.

| Handler | Called as | When |
|---|---|---|
| `tools.handle(name)` | `fn(here, args, caller)`, returning the tool's answer | An agent, or the panel, calls one of the app's tools. See [Tools](#tools). |
| `agents.on_attached`, `on_detached` | `fn(here, channel)` | An agent is attached to the instance, or detached. Tell it what it needs to know. |
| `instances.on_open` | `fn(here, args)`, returning `{title?, data?}` | A new instance opens. |
| `instances.on_close`, `on_sleep` | `fn(here)` | The instance closes, or its task closes and the instance is kept with nothing run for it. |
| `instances.on_folded` | `fn(here, was, title)` | Group `was` was merged into the instance's group. |
| `instances.on_show` | `fn(here, link)` | (1.8) The user asks to see an app with a window of its own. See [A window of its own](#a-window-of-its-own). |
| `settings.on_change` | `fn(settings)` | The user changes the app's settings. See [Settings](#settings). |
| `events.on(types)` | `fn(here, event)` | An event of these types is stored, in any open instance. See [Events](#events). |
| `schedules.on(name)` | `fn(due)`, returning the seconds until a retry, or nothing | One of the app's `[[schedules]]` is due. See [Schedules](#schedules). |
| `edits.guard` | `fn(here, path, caller)`, returning why the agent must not edit the file, or nothing | An agent is about to edit a file with its own tools. Needs capability `edit_guard`. |
| `takes_over` | `fn(instance)`, returning how much it wants the instance | An instance of an app it `replaces` is open. |
| `commands.handle(name)` | `fn(target)` | (1.4) The user picks one of the app's commands. See [Contributions](contributions.md). |
| `requests.get(path)` and the other routes, `panels.on_open`, `panels.on_close` | | The app's panel asks something, or opens and closes. See [Inside Galaxia: the panel](inside-the-panel.md#the-programs-side). |
| `native.on_link` | `fn(link)` | The desktop app's link to the native pages a panel keeps. See [Native views](inside-the-panel.md#native-views). |

A handler that raises a `GalaxiaError` answers with its kind, and a tool's error reaches its agent as an error result.
Any other error answers too, with kind `"error"`, and its traceback goes to the app's log.

## Events

An app keeps what it does as events in the group's log, of the types its `[[events]]` declare. `here.events.insert`
stores them, and `here.events.read` reads them back. An app may read its own types, the context types, and the types
its capability `reads` names.

Rather than polling `events.read`, follow the events:

<div class="langs" markdown>

```python
@galaxia.events.on(["messenger.posted"])
def posted(here, event):                   # each one so far, then each as it is stored, in each open instance
    ...

follower = here.events.on(["user_message"], seen, channel=channel, after=last_row)   # one instance's
follower.close()
```

```ts
galaxia.events.on(["messenger.posted"], (here, event) => {
  // each one so far, then each as it is stored, in each open instance
});

const follower = here.events.on(["user_message"], seen, { channel, after: lastRow }); // one instance's
follower.close();
```

</div>

Each follower keeps its own place (the last row it gave), and subscribes again from there when its stream ends, as when
the program reconnects. It stops when its instance closes.

## Settings

`galaxia.settings.get()` gives `{name: value}` for each of the manifest's `[[settings]]`: the user's value, or else its
default (or, the first time, its `from_config` value). The Apps page shows the settings in the app's details, and checks
each value against its type. When the user changes a setting, the `settings.on_change` handler is called with all of
them.

## Schedules

A schedule is work the program does on its own, at set times:

```toml
[[schedules]]
name = "digest"
at = "08:30"                      # a time of day, or a list of them; or every = "30m"
days = ["mon", "wed", "fri"]      # none: every day
timezone = "America/Los_Angeles"  # none: the computer's
catch_up = true                   # a run missed while the computer was asleep: run once on waking
```

| Key | Meaning |
|---|---|
| `name` | The schedule's name, which its handler is registered for. |
| `at` | A time of day, `HH:MM` on a 24-hour clock, or a list of them. |
| `every` | Instead of `at`: `90s`, `30m` or `6h`, one minute at least, counted from midnight of each day it runs (`6h` is 00:00, 06:00, 12:00 and 18:00). |
| `days` | The days it runs, as the first three letters of each day's name. None: every day. |
| `timezone` | An IANA time zone's name. None: the computer's. |
| `catch_up` | Whether a missed run is run once on waking. By default, true. |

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

A program outside Galaxia runs its schedules on its own clock, connected or not, and keeps their state in its data
folder. Inside Galaxia, Galaxia runs them (see [Inside Galaxia: the backend](inside-the-backend.md)).

## Access control

Galaxia controls two things: which agents may use an app, and what the app may do.

**Which agents may use it.** The manifest's `access` says who may use an instance: `"task"`, the agents in its task, or
`"group"`, every agent of its group. A coordinator agent may use every instance of the groups it is over, either way.

**What it may do.** An app may always read and insert its own events, and answer its own tools. Anything more needs a
capability, asked for in its manifest's `[capabilities]`. Galaxia checks every call against them, from the program and
the panel alike, and refuses a call the app may not make. [The capability check](app-protocol.md#the-capability-check)
in the app protocol gives the exact rules.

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

Where an agent is concerned, the capability needed depends on whether the agent is attached to the app's instance:

- Messaging an agent (`agents.send`, `answer` and `interrupt`) needs `message_agents` for an attached agent, and
  `message_actors` for any other actor of the group.
- Seeing the actors of the group (`agents.list` and `agents.states` with `all`, and `agents.state` of an agent not
  attached) needs `actors`.
- `agents.transcript` reads only an attached agent's, with `transcript`.

An app installed in Galaxia shows its capabilities to the user, who approves them before it is installed. The system
tier's capabilities (`chat`, `home`, `organize`, `layout`, `config`, `manage_apps`, `notifications` and
`contributions`) are for [Galaxia's own apps](galaxias-own-apps.md) alone, and any other app that asks for one is
refused.

## Testing

`FakeGalaxia` gives the program's handlers an object backed by an in-memory Galaxia, in the test's own process. It
checks every call as Galaxia does, against the app's manifest, and records what the app did. Keep the registrations in
a function of their own, `setup(galaxia)`, apart from `connect()`, so that a test can call it with the fake's object.
Galaxia's test apps Notepad (`tests/apps/notepad/`, Python) and Memo (`tests/apps/memo/`, TypeScript) are set up this
way:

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
await fake.setSettings({ remind_after: "30" }); // its settings.onChange told
await fake.close();
```

</div>

- The fake drives every handler: `open`, `close`, `sleep`, `folded`, `attach`, `detach`, `tool`, `text`, `request`
  (with `panel=` to ask as a panel would), `json`, `guard`, `scheduled`, `takes_over`, `native`, `panel_open`,
  `panel_close`, `set_settings`, `reattach`, and (1.4) `command`.
- It answers every call, and records what the app did: the rows it stored, what it told agents, its notices, the
  messages it sent, every call, and the calls Galaxia would have refused.
- Give `FakeGalaxia(setup, data=..., home=...)` the folders that `setup` itself reads.

[Testing an app](testing-an-app.md) covers the rest: an app's tests against a real Galaxia, a panel's unit tests, and
browser tests.

## Protocol versions

The app protocol's version is `<major>.<minor>`, currently 1.11. Within a major version, new versions only add: a call, an
optional parameter, a handler, a manifest key, or a key of an answer. The protocol's definition records the version
each call came in (`since`) and what each minor version added (`added`); see [Versions](app-protocol.md#versions) in
the app protocol.

- An app names the version it needs in its manifest (`galaxia = "1.7"`). An older Galaxia refuses it, and says why.
- The two sides refuse each other when their major versions differ.
- Where a call is newer than the app's minimum version, check for it first: `galaxia.has("agents.interrupt")`. In a
  panel, use the call's camelCase name, `galaxia.has("ui.requestFocus")`, or the definition's name,
  `ui.request_focus`.
