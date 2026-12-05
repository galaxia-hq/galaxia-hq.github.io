---
title: The panel kit
---

The panel kit, the `@galaxia/kit` package, is what every app's panel is built with. Galaxia serves it to each panel on
the panel's own origin, at `/_galaxia/`, and the package also has a fake Galaxia for a panel's unit tests. This page is
for developers who write or test a panel; [The panel](writing-an-app.md#the-panel) in Writing an app describes the
panel's `galaxia` object and how a panel uses it.

## What it contains

| Part | What it is |
|---|---|
| `galaxia.js` | The `galaxia` object that a panel connects with (`await Galaxia.connect()`), served at `/_galaxia/galaxia.js`. It is built on the protocol's core, `@galaxia/protocol`: the definition's calls, the connection, streams and bytes. Its doc comment is its manual. |
| `galaxia.d.ts` | Its public declarations, generated from the interface's definition. |
| `galaxia-system.d.ts` | The system tier's declarations (`galaxia.system`), for Galaxia's own apps alone. |
| `kit.js`, `kit.d.ts` | `agKit`, the panel library, served at `/_galaxia/kit.js`. |
| `kit.css` | The theme's colours, made from `@galaxia/tokens`. |
| `@galaxia/kit/testing` | `FakeGalaxia`, described below. |
| `@galaxia/kit/snapshot` | `snapshotConnect`, for a first-party panel in a snapshot, such as the Sidebar's. A snapshot has no server, so the panel's snapshot build connects to a `FakeGalaxia` fed the snapshot's home, and what the panel asks of Galaxia's page is asked of the snapshot's page (its `SnapshotHost`). |

[The panel library](writing-an-app.md#the-panel-library) in Writing an app lists the paths a panel loads, and what
`agKit` and `kit.css` provide.

## FakeGalaxia: a panel's unit tests

`FakeGalaxia` is an in-memory `galaxia` object. It has the same calls and types as a panel's object, for both the public
contract and the system tier, built from the definition's tables just as `galaxia.js`'s are. Use it for the unit tests
of a panel's code. (For an app's backend, the Python equivalent is `galaxia_app.testing.FakeGalaxia`; see
[Testing](writing-an-app.md#testing).)

```ts
import { FakeGalaxia } from "@galaxia/kit/testing";

const fake = new FakeGalaxia({
  manifest: { name: "notes", label: "Notes", capabilities: { notify: true }, events: [{ name: "notes.added" }] },
  attached: ["c1"],
});
const galaxia = fake.galaxia; // what the panel's code is given: typed GalaxiaFirstParty
fake.answers["agents.list"] = [{ channel: "c1", name: "Ada" }]; // a call's answer: a value,
fake.answers["agents.state"] = ({ channel }) => ({ status: "running" }); // or fn(args) -> it (thrown: refused)
await runThePanel(galaxia);
fake.made("notices.send"); // [{title, text, ...}]: each call's args, in order
fake.calls; // [{call, args}]: every call, as the definition names it
fake.refused; // [{call, kind, message}]: what the platform would have refused
```

The fake runs wherever the panel's tests do: Vitest, jsdom or Node. Import it from `@galaxia/kit/testing`, a package
in Galaxia's own workspace.

### Calls are checked as the platform checks them

Each call goes through the protocol's capability check (the `check` of `@galaxia/protocol`), which the protocol's test
vectors pin just as they pin the server's. It checks:

- the manifest's capabilities;
- the agents attached;
- the call's arguments and their types;
- that the system tier is refused to an app that is not first party.

A refused call rejects with a `GalaxiaError` of its kind (`refused`, `invalid` or `not_found`), as it would in a real
panel.

### Options

| Option | Meaning |
|---|---|
| `manifest` | The app's `app.toml` as data (`name`, `label`, `capabilities`, `events`). Left out, the fake plays one of Galaxia's own apps, first party, asking for every system capability. With `null`, every call is allowed, but its arguments are still checked. |
| `firstParty` | Whether the app comes with Galaxia, which the system tier needs. |
| `instance` | The instance its panel shows (`galaxia.instance`: app, label, group `"g"`, id `"i1"`, ...). With `null`, there is none; Galaxia's page's own client is bound to no instance. |
| `attached` | The channels of the agents attached to it. `agents.attach` and `agents.detach` change `fake.attached`. |
| `calls` | The calls served, as the platform's hello lists them (for `galaxia.has`). Any other call is refused as not served here (`not_found`). By default, these are every public call a panel makes, plus the system tier's calls for the system capabilities it asks for, if it is first party. |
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

A stream's answer (`answers[call]`) is its first item, or `fn(args, stream)`, which pushes the items itself. As Galaxia's
page does, `ui.theme`, `ui.selection`, `ui.mode` and the system tier's `layout.watch` give the current value first
(for `layout.watch`: nothing shown, and the page in front).

### Handlers

The fake drives the handlers a panel registers as Galaxia calls them:

| Method | What it does |
|---|---|
| `fake.tool(name, args, caller)` | Calls a tool the panel answers, and gives its result, `{content, isError}`. |
| `fake.intent(kind, data)` | Sends an intent. |
| `fake.link(form, values, part)` | Opens one of the app's links. |
| `fake.noticeOpened(where, id)` | Reports that a notice was opened. |
| `fake.setSettings(values)` | Keeps the settings, and tells `settings.onChange`. |
| `fake.dropOn(item, x, y)` | (1.4) Drops something on the panel, and gives its `ui.onDrop` handler's answer: whether it took it. |

`galaxia.ui.followPress` is the kit's own and works as it is, on the panel's window's pointer events.
`fake.released()` (1.4) is Galaxia's page saying that the button went up where the frame never heard it, which ends every
press the panel follows.

### The connection

The fake's connection can go as it does when the platform restarts. `fake.drop()` ends each open stream as `"gone"`
and fails every call the same way. `fake.reopen()` opens the connection again, and whatever waits for that is told:
`events.on`, for example, subscribes again from its place. This is how to test a panel's reconnecting.
