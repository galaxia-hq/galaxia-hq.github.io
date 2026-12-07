---
title: Galaxia's own apps
---

Galaxia ships apps of its own, such as Chat, the Sidebar and Settings, in the `apps/` folder of its repository. They
are written as [Writing an app](writing-an-app.md) describes, with the same manifest, SDKs and panel kit. Two things are
theirs alone: they may draw in the screen's own places, and they may use the **system tier**, calls that only Galaxia's
own apps may make.

An app is one of Galaxia's own (first party) when Galaxia reads it from its own folder directly inside that `apps/`
folder. A test can make an app first party by putting its folder in a folder that `GALAXIA_FIRST_PARTY_APPS` names.
Galaxia's own apps can't be uninstalled.

The apps that draw the screen, the places they draw in, and how to change one are described in
[The screen's apps](the-screens-apps.md).

| App | What it does |
|---|---|
| [Chat](the-screens-apps.md#chat) | Every agent's pane: its conversation, and the user's messages to it. |
| [Sidebar](the-screens-apps.md#the-sidebar) | The list of groups, tasks and agents. |
| [Launcher](the-screens-apps.md#the-launcher) | A new tab's page, with the box that starts an agent. |
| [Monitor](the-screens-apps.md#the-monitor) | What every agent is doing, over the whole screen. |
| [Groups](the-screens-apps.md#groups) | Arranges groups and folders. |
| [Notifications](the-screens-apps.md#notifications) | Notifications, in the bottom right corner. |
| [Settings](the-screens-apps.md#settings) | Galaxia's settings, its apps and its machines. |
| Executor | Runs agents' commands and file tools. It has no panel. See [Executors](executors.md). |
| File activity | Records which files agents' calls read and changed. It has no panel. See [Context sources](context-sources.md). |

## The system tier

Besides the public contract that every app uses, Galaxia has a system tier: calls that only its own apps may make. Each
needs a system capability, which only a first-party app may ask for. Galaxia refuses any other app that asks for one,
when it is installed or when it connects, and says why. Any other app's system calls are refused, whatever its manifest
says.

| Capability | What it gives |
|---|---|
| `chat` | An agent's pane: its conversation (`agents.view`, `agents.history`, `agents.events`), messages, answers and stops sent as the user, its terminal (`agents.terminal`, `agents.type`), and renaming, closing and reopening the agent. |
| `home` | The home: its groups, tasks and actors, as they change (`home.read`, `home.watch`), and the apps listed. |
| `organize` | Arranging the home: making, moving, merging and closing groups, folders and tasks (`tree.*`), starting actors and coordinator agents, and opening and closing apps. |
| `layout` | The screen's layout: what is shown where, tabs, and panel menus (`layout.*`). |
| `config` | Galaxia's settings, such as the Gatherer's model (`config.*`). |
| `manage_apps` | Installing, updating and removing apps, the machines Galaxia reaches, and updating Galaxia itself. |
| `notifications` | Showing and settling notifications, and the computer's own (`notify.*`). |
| `contributions` | Drawing other apps' [UI extensions](ui-extensions.md). `contributions.watch` streams every app's UI extensions, as they change. `commands.run(app, command, target)` runs a command the user picked, and is refused unless the app offers that command there and `target` has the point's shape. |

The system tier isn't part of the protocol: none of it is in the protocol's schema, the SDKs' public types or
`galaxia.d.ts`. It can change in any commit, because its only callers are built and tested with it in Galaxia's
repository.

## Using it

A first-party app reaches the system tier through `galaxia_app.system` in Python and `@galaxia/app/system` in
TypeScript. These are typed separately, so other apps' types don't show them:

<div class="langs" markdown>

```python
from galaxia_app import system

pane = system.at(here)
for item in pane.agents.view(channel):
    draw(item)
```

```ts
import { system } from "@galaxia/app/system";

const pane = system.at(here);
for await (const item of pane.agents.view(channel)) draw(item);
```

</div>

For system calls bound to no instance, a backend uses `system.of(galaxia)`, and each call names its agent's `group`.
Chat, whose panels are bound to no instance, makes its calls this way. In a panel, the system tier is
`galaxia.system`, declared in `galaxia-system.d.ts` beside `galaxia.d.ts`.

A snapshot is a standalone page of Galaxia with a home's data inside it, and no server behind it. A first-party panel
shown in one, such as the Sidebar, needs a snapshot build. That build connects with `snapshotConnect`, from
`@galaxia/kit/snapshot`, to a fake Galaxia given the snapshot's home. The snapshot's page answers what the panel asks
of Galaxia's page.
