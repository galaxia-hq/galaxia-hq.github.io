---
title: Apps outside Galaxia
---

(1.7) An app doesn't have to be installed in Galaxia, or started by it. A program you run yourself, such as a script,
a desktop app or a program on another machine, can connect to the Galaxia it finds and work as an installed app does:
agents get its tools, its instance opens in the platform, it records events and it can message agents. So any app you
build can use Galaxia's agents, with the context of everything else the user does in Galaxia, without running agents
or managing their context itself.

Such an app is written as [Writing an app](writing-an-app.md) describes: the same manifest, the same `galaxia` object
and the same handlers. Only how it connects, and a few things that follow from running on its own, are different.

For a whole example, see [Messenger](https://github.com/galaxia-hq/Galaxia/tree/main/examples/messenger), in
Galaxia's repository: a messaging app with its own page, where you write to your agents and they answer. Its README says
how to run it.

## Connecting

<div class="langs" markdown>

```python
from galaxia_app import connect

galaxia = connect()                      # its app.toml from the folder it runs in; the Galaxia of ~/.galaxia
galaxia = connect(url="http://127.0.0.1:4200", manifest="path/to/app.toml", group="research")
setup(galaxia)
galaxia.run()                            # until galaxia.close()
```

```ts
import { connect } from "@galaxia/app";

const galaxia = await connect({ group: "research" }); // its manifest: ./app.toml (or `manifest`)
setup(galaxia);
await galaxia.run(); // until galaxia.close()
```

</div>

`connect()` finds out three things, each from an argument, else an environment variable, else a default:

| What | Argument | Else | Else |
|---|---|---|---|
| Where Galaxia is | `url` | `GALAXIA_URL` | the home's `run/address.json` (in `$GALAXIA_HOME`, else `~/.galaxia`), read again each time it connects |
| Who the app is | `manifest`: the data, an `app.toml`, or its folder | `GALAXIA_MANIFEST` | `./app.toml` |
| Which group its instance opens in | `group` | `GALAXIA_GROUP` | the group `galaxia claude` starts in |
| Where its window is filed in the list, as it first opens | `place` | `GALAXIA_PLACE` | |

An app opened per folder also gives its `folder`. Its manifest's `[backend]` may be left out, since the program is its
own backend. Reading an `app.toml` in Python needs Python 3.11.

## Running on its own

- **Without Galaxia,** with no Galaxia running or its connection lost, the program goes on. Its calls fail with `Gone`
  ("not connected"), `galaxia.connected` says so, and it connects again by itself, waiting longer each time, with its
  instance, its handlers and its event followers kept.
- **Its tools while it isn't running:** Galaxia keeps its manifest, so its tools still show to agents, and answer that
  it isn't running.
- **Ending:** `galaxia.run()` returns once you call `galaxia.close()`, or once Galaxia refuses the app. Until then the
  program runs on, connected or not.
- **Its schedules** run on its own clock, connected or not, with their state in its data folder. The platform runs none
  of a connected app's.
- **Files:** a file it answers with (`Response.file_at`) is sent as its bytes, since Galaxia may be on another machine.
- **Its name:** the name of an app installed in Galaxia is refused. Uninstall that app, or name yours differently.

## A window of its own

(1.8) An app with a window of its own, such as a desktop app, says so when it connects (`connect(window=True)`, or with
`{bundle, url}`), and brings the window forward when the user asks to see it:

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

With `launch`, Galaxia can start the app again, the way it was started, when the user asks to see it while it isn't
running.

## A panel in Galaxia's page

(1.9) A connected app's manifest may have a `[panel]` too, which opens in Galaxia's page as an installed app's panel
does. Galaxia may be on another machine, so it asks the app for the panel's files rather than reading them from disk.
The SDK answers this itself, with the files of the panel's folder: the folder of `[panel] entry`, beside the app's
`app.toml`, and nothing outside it. The panel uses the panel kit, `galaxia.request` and the backend's routes, as any
panel does.
