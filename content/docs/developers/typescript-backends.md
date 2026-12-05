---
title: TypeScript backends
---

This page is for developers who want to write an app's backend in TypeScript or JavaScript, with the `@galaxia/app`
package, as `galaxia_app` is used for a Python backend. It follows [Writing an app](writing-an-app.md): the manifest,
the panel, capabilities, the system tier and versions are the same for both kinds of backend, and are described there.

A TypeScript backend is a plain Node program that talks to Galaxia over its standard input and output, with the
protocol that [the app protocol](app-protocol.md) specifies. `@galaxia/app` is built on the protocol's core,
`@galaxia/protocol`, which the panel kit and Galaxia's page share.

## The example: Memo

The example is Memo, Galaxia's test app for `@galaxia/app`, in `tests/apps/memo/` in Galaxia's repository. It is
Notepad's backend, ported to TypeScript. To start an app, copy its layout:

```text
memo/
  app.toml                the manifest: [backend] command = ["node", "dist/backend.mjs"]
  package.json            its dependencies (@galaxia/app among them) and its build
  build.mjs               src/main.ts and all it imports bundled into dist/backend.mjs
  src/backend.ts          setup(galaxia): what it answers
  src/main.ts             the program: connect, setup, run
  src/backend.test.ts     its unit tests (FakeGalaxia)
  panel/index.html        the panel, as any app's
  dist/backend.mjs        what is built: what runs
```

## The backend

`setup` registers what the backend answers:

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
```

The program connects, calls `setup`, and runs:

```ts
// src/main.ts: what its manifest's command runs, built
import { connect } from "@galaxia/app";
import { setup } from "./backend.ts";

const galaxia = await connect(); // the hello; every later connect() gives the same object
setup(galaxia);
await galaxia.run(); // served until the platform closes the connection
// what follows run() is the program's cleanup
```

### How it runs

The platform starts the backend when it is first needed, in the app's folder, and restarts it if it dies. A call to a
handler that arrives before `galaxia.run()` waits for it, so everything `setup` registers is in place first.

Handlers may be async. Each call is answered on its own, so a call made while another waits is answered meanwhile: for
example, the app can ask Galaxia something while Galaxia waits for its tool's answer.

Once `run()` resolves, let go of whatever keeps the process alive, such as a server or an interval, so that the
process ends. (`unref()` a timer that shouldn't keep it alive.) Otherwise the platform ends the process 5 seconds after
closing its stdin.

When the platform holds a backend through a supervisor, it may attach the backend again in the middle of a session,
after the stream to it dropped. The SDK handles the platform's reattach hello itself (see
[Reattaching](app-protocol.md#reattaching) in the app protocol): each call that is waiting rejects with `Gone`, each stream ends, and the app's
handlers and state carry on as they were. The SDK's first hello says that it accepts a reattach (`reattach: true`).

### Standard output belongs to the protocol

Importing `@galaxia/app` in a process that the platform started takes stdin and stdout for the protocol at once. From
then on, `console.log` (yours, a library's, or a child process's that was given the process's stdout) goes to the
app's log, `<home>/apps/memo/log`.

The backend's child processes inherit neither the connection nor the platform's mark (`GALAXIA_APP`), so a child
process that imports `@galaxia/app` is not an app: its `connect()` rejects with a `GalaxiaError` of kind
`not_started`. Test your backend with `FakeGalaxia` (see [Testing](#testing)).

A program you run yourself, not installed in Galaxia, connects the same way and works as an installed app does, as
[Apps Galaxia did not start](writing-an-app.md#apps-galaxia-did-not-start) describes for Python:

```ts
const galaxia = await connect({ group: "research" }); // its manifest: ./app.toml (or `manifest`)
```

A test harness's fixed clock reaches a TypeScript backend as it reaches a Python one: through `GALAXIA_CLOCK_BEHIND`,
`Date.now()` and `new Date()` are held back.

### Calls

`galaxia.at(instance)`, called `here` in the examples, has every call of the definition for that instance. The calls
are named `<part>.<what>`, in camelCase as the panel's are (`here.docs.clearZone`), and typed from the definition. A
call takes its required parameters in order and its optional ones in an object after them. It returns a promise of its
answer, or, for a call that a stream answers, a `GalaxiaStream`, which supports `for await`, `.on(fn)` and `.close()`.

```ts
await here.agents.send(channel, "hi");
const rows = await here.events.read(["memo.added"], { after: 10, limit: 50 });
await here.notices.send("Done", { text: "the build passed", show: ["ag", "system"] });
for await (const { channel, state } of here.agents.states()) draw(channel, state);
```

[Calls](writing-an-app.md#calls) in the Python guide lists the parts and their calls.

The unbound `galaxia` object has what belongs to the app as a whole: `instances.list()`, `data.folder()`,
`data.home()`, `settings.get()`, `events.on(...)`, `galaxia.app`, `galaxia.label`, `galaxia.protocol` and
`galaxia.has("<call>")`. Given an instance's id rather than one of the instances that `instances.list()` returns,
`galaxia.at(id)` returns a promise of the instance, looked up.

#### Refusals

A refusal rejects with a `GalaxiaError` of its kind. Each kind is a class: `Refused`, `NotFound`, `Invalid` and `Gone`.
`Busy` is a `Refused` that may pass later, such as a message to an agent whose terminal is busy. Retry `Busy`, and not
the others:

```ts
import { Busy } from "@galaxia/app";
try {
  await here.agents.send(channel, text);
} catch (e) {
  if (e instanceof Busy) later(channel, text);
  else throw e;
}
```

### Handlers

Each registration is a call on the unbound object, and returns the function it was given.

| Registration | Called as |
|---|---|
| `galaxia.tools.handle(name, fn)` | `fn(here, args, caller)`, returning a `ToolResult`, text or JSON. Returning nothing answers "done". `caller.channel` is the calling agent's channel, or `null` for the user. A call from the panel carries the panel's id in `caller.panel`. |
| `galaxia.agents.onAttached(fn)`, `onDetached` | `fn(here, channel)` |
| `galaxia.instances.onOpen(fn)` | `fn(here, args)`, returning `{title?, data?}` |
| `galaxia.instances.onClose(fn)`, `onSleep` | `fn(here)` |
| `galaxia.instances.onFolded(fn)` | `fn(here, was, title)` |
| `galaxia.requests.get(path, fn)`, `post(path, fn, {raw})`, `route(method, path, fn, {raw})` | `fn(here, data, values, request)`, for the panel's requests (see [The panel's requests](#the-panels-requests)) |
| `galaxia.requests.handle(fn)` | `fn(here or null, request)`, for any request that no route takes |
| `galaxia.panels.onOpen(fn)`, `onClose` | `fn(here, panel)` |
| `galaxia.settings.onChange(fn)` | `fn(settings)` |
| `galaxia.events.on(types, fn, {channel, after})` | `fn(here, event)`, for each event of each open instance, as it comes. `here.events.on(...)` follows one instance's. |
| `galaxia.schedules.on(name, fn)` | `fn(due)`, returning the seconds until a retry, or nothing |
| `galaxia.commands.handle(name, fn)` | `fn(target)`, returning its own answer. (1.4) Called when the user picks one of the app's `[[commands]]`, on `target`. |
| `galaxia.edits.guard(fn)` | `fn(here, path, caller)`, returning why the agent must not edit the file, or nothing. Needs capability `edit_guard`. |
| `galaxia.native.onLink(fn)` | `fn(link)`, which takes each message from the desktop app. Needs capability `native_view`. |
| `galaxia.takesOver(fn)` | `fn(instance)`, returning how much it wants an instance of an app it `replaces` |

A handler that throws a `GalaxiaError` answers with its kind; a tool's error reaches its agent as an error result. Any
other error answers too, with kind `"error"`, and its stack goes to the app's log.

### Telling agents

`here.agents.tell(text, { channel, source, author, timestamp, id })` works as described in
[Telling agents](writing-an-app.md#telling-agents) in the Python guide, and needs capability `context`.

## The panel's requests

Routes are one function for each method and path, with JSON in and out:

```ts
import { Invalid, Response } from "@galaxia/app";

galaxia.requests.get("notes/<n>", (here, query, { n }) => ({ n: Number(n) })); // "<name>" a segment; "<rest...>" the rest
galaxia.requests.post("remind", (here, body: { after?: number }, values, request) => {
  // POST: the JSON body
  if (typeof body.after !== "number" || body.after < 0) throw new Invalid("after: seconds"); // 400 {"error": "invalid", ...}
  return { in: body.after, panel: request.panel };
});
galaxia.requests.post("image", (here, data: Uint8Array) => keep(data), { raw: true }); // the body's bytes as they came
```

A route returns JSON or a `Response`. A thrown error answers with its status, as `{"error": kind, "message"}`:

| Thrown | Status |
|---|---|
| `Invalid` | 400 |
| `Refused` | 403 |
| `NotFound` | 404 |
| `Busy` | 409 |
| any other `GalaxiaError` | 500 |

A body that is not JSON, for a route that is not `raw`, is answered with 400 before the function runs.

These answers are not JSON:

- `Response.fileAt(path, { mediaType, filename, download, root })` is a file on disk that the platform serves itself,
  with ranges, from the folders the app may serve.
- `Response.stream(items)` is a stream of frames. Each frame is `[head, data]` (a JSON object, and a `Uint8Array` or
  `null`), `{head, data}`, or a head alone. `items` can be any iterable or async iterable, such as a generator. The
  panel reads the frames with `galaxia.stream(path)`.
- `Response.events(items)` sends server-sent events, each `[name, value]`.
- `Response.chunks(items)` sends a body piece by piece.
- `Response.json(value, status)`, `Response.text(text)` and `Response.error(kind, message)`.

[The panel's requests](writing-an-app.md#the-panels-requests) in the Python guide shows how the panel asks.

## Testing

### Unit tests

`FakeGalaxia`, from `@galaxia/app/testing`, connects the app, in the test's process, to an in-memory platform. The
platform answers every call of the definition, checks each one against the app's manifest as the real platform does,
and records what the app did. The check is the protocol's capability check, which the protocol's test vectors pin.
The fake talks to the app over the protocol itself, through a pair of pipes.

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
await fake.request(inst, "POST", "remind", { body: { after: 5 }, panel }); // a Response; a stream's `items`
await fake.setSettings({ remind_after: "30" }); // its settings.onChange told
await fake.close();
```

The fake drives every handler with these methods: `open`, `close`, `sleep`, `folded`, `attach`, `detach`, `tool`,
`text`, `request`, `json`, `guard`, `scheduled`, `takesOver`, `native`, `panelOpen`, `panelClose`, `setSettings`,
`endSubscriptions`, `reattach`, and (1.4) `command`.

It records and answers as the Python fake does:

- what the app did: `rows`, `told`, `notices`, `sent`, `calls` and `refused`;
- what it answers: `states`, `settings` and `answers`;
- for one of Galaxia's own apps, `fake.pane`, the system tier's agent's pane.

Its options are `folder` or `manifest` (made with `manifestOf(data)`), `data`, `home`, `docs` and `calls`.

### Conformance

Run the conformance check against the built backend:

```sh
python -m galaxia_app.conformance --app . -- node dist/backend.mjs
```

### Against a real platform, and in a browser

Test a TypeScript app as any other app; [Testing an app](testing-an-app.md) describes how. `galaxia.testing` runs the
command in the app's manifest.

## Building, installing and running

A TypeScript app's backend runs as **one built file**. Its build bundles the program and everything it imports,
`@galaxia/app` and any other dependency, into one ES module for Node. The manifest's command runs that file:
`command = ["node", "dist/backend.mjs"]`, in the app's folder, on the Node found on PATH (version 22 or newer). Memo's
`build.mjs` is a dozen lines of rolldown, and any bundler that targets Node will do.

So installing a TypeScript app installs nothing for it: no `npm install`, no install scripts and no network access.
The copied folder holds everything the backend runs on; its `node_modules`, if it has any, are left behind, because they
belong to its build. For that reason, an app's repository keeps the built file in it, or a release does. A dependency
that can't be bundled, such as a native addon, is not supported yet.

A Python app gets its own environment when it is installed (see [Installing](writing-an-app.md#installing)); a
TypeScript app needs none.

The SDK speaks the protocol's major version, which is checked in the hellos. Check for a call from a newer minor
version with `galaxia.has(...)`.

For now, `@galaxia/app` is a package in Galaxia's own workspace. An app in Galaxia's repository depends on it as
`workspace:*`, and an app outside the repository builds against a checkout of Galaxia.

## The system tier

One of Galaxia's own apps, first party and shipped in Galaxia's `apps/` folder, reaches the system tier through
`@galaxia/app/system`. It is typed separately, so no other app's types show it:

```ts
import { system } from "@galaxia/app/system";
const pane = system.at(here);
for await (const item of pane.agents.view(channel)) draw(item);
```

The backend can also make system calls bound to no instance, with `system.of(galaxia)`, each call naming its agent's
`group`. An app whose panels are bound to no instance must make them this way, as Chat does for every agent's pane. Any
other app is refused each system call, as [The system tier](writing-an-app.md#the-system-tier) in the Python guide
explains.
