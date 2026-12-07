---
title: Galaxia's own apps
---

Much of Galaxia's screen is made of apps: Chat, the Sidebar, Settings and others, shipped with Galaxia in the `apps/`
folder of its repository. They are written as [Writing an app](writing-an-app.md) describes, with the same manifest,
SDKs and panel kit. Two things are theirs alone: they may draw in the screen's own places, and they may use the
**system tier**, calls that only Galaxia's own apps may make.

An app is one of Galaxia's own (first party) when it is read from a folder of its own directly in that `apps/` folder.
A test makes an app first party by putting its folder in a folder that `GALAXIA_FIRST_PARTY_APPS` names.

| App | Where it draws | What it does |
|---|---|---|
| Chat | `agent`: every agent's pane | An agent's conversation, and the user's messages to it. |
| Sidebar | `side` | The list of groups, tasks and actors. |
| Launcher | `new_tab` | A new tab's page, with the box that starts an actor. |
| Monitor | `overlay` | What every actor is doing, over the whole screen. |
| Groups | `overlay` | Groups and folders, arranged. |
| Notifications | `corner` | Notifications, in the bottom right corner. |
| Settings | a panel | Galaxia's settings, its apps and its machines. |
| Executor | no panel | Agents' commands and file tools. See [Executors](executors.md). |
| File activity | no panel | Which files agents' calls read and changed. See [Context sources](context-sources.md). |

## The screen's own places

(1.4) `[panel] slot` says where an app's panel draws. Any app's panel can be `"panel"`, the default, a panel of a task.
The other slots are the screen's own places, each for a first-party app alone:

| Slot | Where it draws |
|---|---|
| `side` | A column at the left of the screen. One app. |
| `corner` | The bottom right corner, as tall as `ui.compactHeight` asks (0: hidden). One app. |
| `new_tab` | A new tab's page. One app. |
| `overlay` | Over the whole screen while it is open, opened from the command palette or by the page, and closed by Esc or `ui.close`. Any number of apps, one shown at a time. |
| `agent` | Every agent's pane: a panel for each, bound to no instance, which the page tells its agent (`ui.pane`). One app. |

A slot's app has one instance, the home's own, in no group, which the compositor opens. Where two apps ask for a slot
that has room for one, the second is refused.

## The system tier

Besides the public contract, which every app uses, Galaxia has a system tier: calls that only its own apps may make.
Each needs a system capability, which only a first-party app may ask for. Installing any other app that asks for one is
refused, with the reason, and any other app is refused each system call, whatever its manifest says.

| Capability | What it gives |
|---|---|
| `chat` | An agent's pane: its conversation (`agents.view`, `agents.history`, `agents.events`), messages, answers and stops as the user, its terminal (`agents.terminal`, `agents.type`), and renaming, closing and reopening it. |
| `home` | The home: its groups, tasks and actors, as they change (`home.read`, `home.watch`), and the apps listed. |
| `organize` | Arranging the home: making, moving, merging and closing groups, folders and tasks (`tree.*`), starting actors and coordinator agents, and opening and closing apps. |
| `layout` | The screen's layout: what is shown where, tabs, and panel menus (`layout.*`). |
| `config` | Galaxia's settings, such as the Gatherer's model (`config.*`). |
| `manage_apps` | Installing, updating and removing apps, the machines Galaxia reaches, and Galaxia's own update. |
| `notifications` | Saying and settling notifications, and the computer's own (`notify.*`). |
| `contributions` | Drawing other apps' [contributions](contributions.md): `contributions.watch` streams what every app contributes, as it changes, and `commands.run(app, command, target)` runs one the user picked. It is refused unless the app offers that command there and `target` has the point's shape. |

The system tier is versioned with Galaxia itself, and changes without notice, in any commit, because its only callers
are built and tested with it in the same repository. It is not part of the protocol: none of it is in a version's
schema, in the SDKs' public types or in `galaxia.d.ts`.

## Using it

A first-party app reaches the system tier through `galaxia_app.system` in Python and `@galaxia/app/system` in
TypeScript, which is typed apart so that no other app's types show it:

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

A backend's system calls bound to no instance use `system.of(galaxia)`, and each names its agent's `group`. An app
whose panels are bound to no instance, such as Chat, makes its calls this way. On the panel's side, the system tier is
`galaxia.system`, declared in `galaxia-system.d.ts` beside `galaxia.d.ts`.

A first-party panel shown in a snapshot, such as the Sidebar's, has no server behind it. Its snapshot build connects
with `snapshotConnect`, from `@galaxia/kit/snapshot`, to a fake Galaxia fed the snapshot's home, and what it asks of
Galaxia's page goes to the snapshot's page instead.
