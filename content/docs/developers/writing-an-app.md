---
title: Overview
---

A Galaxia app is a program with a manifest. It connects to Galaxia, offers tools to agents, messages them, and adds
what it knows to their context. An app can run in two ways:

- **Standalone:** a program you start yourself, such as a script, a desktop app or a program on another machine. It
  uses Galaxia's agents, with the context of everything else the user does in Galaxia, without running agents or
  managing their context itself. [Standalone apps with Galaxia agents](standalone-apps.md) is the main guide: setting
  an app up, working with agents, and everything an app specifies.
- **Inside Galaxia:** installed in Galaxia, the same program becomes the app's backend, which Galaxia starts and keeps
  running, and the app can show a panel beside the agents' conversations. [Apps inside Galaxia](inside-galaxia.md) covers
  only what changes, so read the main guide first.

Some apps play a special part: [context sources](context-sources.md) add to agents' context before each model call,
and [executors](executors.md) run agents' commands and file tools. Any app can also add commands, menu items and
badges to Galaxia's own screen: see [UI extensions](ui-extensions.md).

## What an app is

An app has up to three parts:

| Part | What it is | When it is needed |
|---|---|---|
| The manifest, `app.toml` | What the app is, what it gives agents, and what it may do. | Always. |
| The program | The app's code, in Python or TypeScript. A standalone app's program is one you run. Inside Galaxia, it is the app's backend, which Galaxia runs. | For anything that runs on the computer, such as its tools. An app whose panel answers all its tools needs none. |
| The panel | A web page that Galaxia shows in a task. See [Apps inside Galaxia: the panel](inside-galaxia.md#the-panel). | For anything the user sees in Galaxia. |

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

Each example in these pages has a tab for each language, and the docs remember the one you pick. Calls and handlers
are named in their Python form, except the panel's, which are in camelCase since the panel is a web page.
