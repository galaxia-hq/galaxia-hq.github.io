---
title: "Inside Galaxia: the backend"
---

An app can be installed in Galaxia, rather than run by you. Its program is then the app's **backend**: Galaxia starts
it, keeps it running, and talks to it over its standard input and output. Its code is written as
[Outside Galaxia](writing-an-app.md) describes, with the same manifest, calls and handlers. This page covers only what
changes, and what an installed backend gains.

## What changes

| | Outside Galaxia | Installed in Galaxia |
|---|---|---|
| Who starts it | You. | Galaxia, in the app's folder, when it is first needed. It restarts the backend if it dies. |
| How it talks to Galaxia | A WebSocket to Galaxia's address. | Its standard input and output. |
| Its manifest | Sent when it connects. | Read from the app's folder, `<home>/apps/<name>/app.toml`, with a `[backend]`. |
| Its capabilities | Declared in the manifest it connects with. | Shown to the user, who approves them, before the app is installed. |
| While it isn't running | Its tools answer that it isn't running, until it connects again. | Galaxia starts it. |
| A file it answers with | Sent as its bytes. | Served by Galaxia from disk, with ranges. |
| Its environment | Whatever you run it in. | Its own, made when it is installed. |

## The backend

The manifest names the command that runs the backend:

```toml
[backend]
command = ["python", "-m", "notepad.backend"]    # a Python backend, run in the app's folder
# command = ["node", "dist/backend.mjs"]         # a TypeScript backend, built into one file
```

A first `"python"` is the Python of the app's own environment, or else Galaxia's. The backend connects with no
arguments, since Galaxia started it and the connection is its standard input and output. Galaxia's test app Notepad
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
    galaxia = connect()                             # the hello, over its standard input and output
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

const galaxia = await connect(); // the hello, over its standard input and output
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
  ends the process 5 seconds after closing its standard input.
- **Reattached:** when Galaxia holds a backend through a supervisor, it may attach the backend again in the middle of a
  session, after the stream to it dropped. The SDK handles this itself (see [Reattaching](app-protocol.md#reattaching)
  in the app protocol): each call that is waiting fails with `Gone`, each stream ends, and the app's handlers and state
  carry on as they were.

### Standard output belongs to the protocol

Import the SDK before anything that prints. In a process that Galaxia started, the import takes standard input and
output for the protocol, so anything printed later (yours, a library's or a child process's) goes to the app's log,
`<home>/apps/<name>/log`.

The backend's child processes inherit neither the connection nor Galaxia's mark (`GALAXIA_APP`), so a child process
that imports the SDK is not an app: its `connect()` fails with a `GalaxiaError` of kind `not_started`.

## What Galaxia does for it

- **Its schedules:** Galaxia runs the app's `[[schedules]]`. See [Schedules](#schedules).
- **Its files:** `Response.file_at(path, media_type, filename, download=False)` (in TypeScript,
  `Response.fileAt(path, { mediaType, filename, download, root })`) answers a request with a file on disk that Galaxia
  serves itself, with ranges, so a video can seek and a large PDF loads in parts. The bytes never go through the
  backend's standard output. Galaxia serves only a regular file under the app's data folder, the instance's folder or
  the app's own folder (with capability `docs`, also under a `root` that it names). Anything else is refused with 403.
- **Its own processes:** with capability `processes`, Galaxia starts the backend as a client of its machine's
  supervisor, and the backend can run processes of its own there, which keep running while the backend restarts.
  Galaxia's Executor app runs agents' background commands this way.
- **Its capabilities:** the user approves them when the app is installed, and the Apps page shows them.

## Schedules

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

## Testing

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
