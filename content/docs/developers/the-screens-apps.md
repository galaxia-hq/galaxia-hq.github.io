---
title: The screen's apps
---

Most of what you see in Galaxia is drawn by apps. The list at the left is the Sidebar, every agent's conversation is
Chat, a new tab's page is the Launcher, the pop-ups in the corner are Notifications, and the Monitor and Groups open
over the whole screen. Galaxia's page itself draws only the frame around them: the top bar, the tabs, the command
palette and each panel's frame.

There are two ways to customize Galaxia's UI:

- **Change one of these apps.** They are [Galaxia's own apps](galaxias-own-apps.md), in the `apps/` folder of its
  repository, written as any app is, with the system tier besides. Changing one means changing Galaxia: see
  [Changing one](#changing-one).
- **Add to them from any app,** with [contributions](contributions.md): commands in their menus and in the command
  palette, badges on agents' rows, and items in the top bar. These apps draw them, each at its own
  [contribution points](contributions.md#contribution-points).

## The screen's places

(1.4) `[panel] slot` says where an app's panel draws. Any app's panel can be `"panel"`, the default, a panel of a task.
The other slots are the screen's own places, each for one of Galaxia's own apps alone:

| Slot | Where it draws | The app there | When it shows |
|---|---|---|---|
| `side` | A column at the left of the screen. One app. | [The Sidebar](#the-sidebar) | Always, unless the user hides the list. |
| `agent` | Every agent's pane: a panel for each, bound to no instance, which the page tells its agent (`ui.pane`). One app. | [Chat](#chat) | With each agent's pane. |
| `new_tab` | A new tab's page. One app. | [The Launcher](#the-launcher) | In a new tab. |
| `corner` | The bottom right corner, as tall as `ui.compactHeight` asks (0: hidden). One app. | [Notifications](#notifications) | While it has something to show. |
| `overlay` | Over the whole screen. Any number of apps, one shown at a time. | [The Monitor](#the-monitor), [Groups](#groups) | Opened by its own way in, or by "Open \<app\>" in the command palette; closed by Esc or `ui.close`. |

A slot's app has one instance, the home's own, in no group, which the page opens. Where two apps ask for a slot that has
room for one, the second is refused. [Settings](#settings) is a panel of the ordinary kind, the home's own instance.

## The apps

Each app below says what it draws, what it lets the user set, which contribution points it draws, and the system
capabilities it uses (see [The system tier](galaxias-own-apps.md#the-system-tier)). Each panel is written in TypeScript
with React, in `apps/<name>/panel/src/`.

### The Sidebar

The list at the left of the screen (`side`): each group's folders, tasks, agents and apps, or, folded, a narrow rail of
them. Its popups are an item's hover card (`card`), its menus (`menu`) and the box that starts an agent (`start`).

- **Contribution points it draws:** `actor.row`, menus and badges on each agent's row; `task`, a task's menu.
- **System capabilities:** `home` (the home followed: groups, tasks, agents and apps), `organize` (folders, groups and
  tasks made, moved and closed; agents saved for later; apps renamed, put to sleep and closed), `layout` (what the page
  shows, and an item shown or closed there), `chat` (an agent renamed, closed or forgotten, and where it runs),
  `notifications` and `contributions`.
- **Its code:** `apps/sidebar/panel/`. It has no backend.

### Chat

Every agent's pane (`agent`): its conversation, its terminal, its history, and what Galaxia did for it (Details). The
page gives Chat a panel for each agent's pane, and tells each one which agent it shows. A minimized pane draws Chat's
small form (`compact`).

- **What the user sets:** `earlier_turns`, how a conversation's turns before the latest start: the user's messages
  only (`messages`, the default), or whole.
- **Contribution points it draws:** `actor.pane`, the menu of an agent's pane.
- **System capabilities:** `chat` (the agent's conversation, its terminal, and messages, answers and stops as the user),
  `notifications` and `contributions`.
- **Its code:** `apps/chat/panel/`, and a TypeScript backend, `apps/chat/backend/`, which works out what Chat shows of
  a conversation.

### The Launcher

A new tab's page (`new_tab`): a box whose message starts an agent, where it starts (its group, its folder and its
harness), and the apps that can open in the tab instead.

- **System capabilities:** `home`, `organize` (an agent made and filed; an app opened), `chat` (the new agent's first
  message), `layout` (what was started shown; the tab, its draft and the start picked) and `notifications`.
- **Its code:** `apps/launcher/panel/`.

### Notifications

The screen's bottom right corner (`corner`): what wants the user, popped up there. That is apps' notifications, and
agents waiting for the user or stopped on an error. When Galaxia isn't in front, it also shows them as the computer's
own notifications.

- **What the user sets:** `actors` ("Actors too"), whether agents waiting or stopped also pop up, not only apps'
  notifications; and `system` ("On this computer too"). Both are on by default.
- **Contribution points it draws:** `notice`, a notification's menu.
- **System capabilities:** `home`, `layout` (what the page shows; an agent shown), `notifications` (a notification
  opened, and the computer's own shown) and `contributions`.
- **Its code:** `apps/notifications/panel/`.

### The Monitor

Every agent's latest turn, as a card each, over the whole screen (`overlay`). Its button is in the top bar.

- **System capabilities:** `home`, `chat` (each card's turn, as the agent goes on), `layout` (a card's agent shown; the
  agents open in a pane marked) and `notifications`.
- **Its code:** `apps/monitor/panel/`, and a TypeScript backend, `apps/monitor/backend/`, which makes the cards.

### Groups

Manage groups (`overlay`): who shares context with whom. It shows each group's folders and agents, and merges, splits
and moves groups. It opens from the list's "Manage groups".

- **System capabilities:** `home`, `organize` (groups merged, split and moved; folders made and filed), `layout` (the
  page following what a change took) and `notifications`.
- **Its code:** `apps/groups/panel/`.

### Settings

Galaxia's settings and the page's look, the apps installed (installing, updating and removing them, and each app's own
settings), and the machines Galaxia reaches. It is an ordinary panel, the home's own instance, opened from the logo's
menu. Its links open it at a place: `ag://settings/general`, `model` (the Gatherer's model), `apps`, `apps/<name>`,
`machines`, and `request/<id>` (an agent's request to install, update or remove an app, put to the user).

- **System capabilities:** `config` (Galaxia's settings and the page's look), `manage_apps` (installing, updating and
  removing apps; adding machines), `home`, `organize`, `layout`, `chat` (an agent started from a machine's Diagnose) and
  `notifications`. It also asks the public capability `machines`.
- **Its code:** `apps/settings/panel/`.

## What the page draws itself

The page, `frontend/compositor/` in Galaxia's repository, draws the frame that holds these apps. It also draws four
contribution points:

- the top bar, with each app's `status` items and the Monitor's button;
- the tabs, with the `tab` menu;
- each panel's frame, with the `panel` menu;
- the command palette (`palette`), with each app's commands and "Open \<app\>" for the overlay's apps.

## Changing one

These apps are part of Galaxia. None of them can be uninstalled, and an installed app with the same name never takes
one's place. To change one:

1. Work in a checkout of Galaxia, as [Developing Galaxia](developing-galaxia.md#set-up-a-checkout) describes, and run
   Galaxia from it.
2. Change the app in `apps/<name>/`: its panel in `panel/src/`, its backend in `backend/src/` where it has one, and its
   manifest, `app.toml`.
3. Build it. Galaxia rebuilds a panel or backend that is older than its source when it starts, and
   `node build.mjs --if-needed` builds it at once (see [The build](developing-galaxia.md#the-build)).

Each panel is a package of the front end's workspace, built with Vite into its `dist/`. It is built only on the
workspace's packages, `@galaxia/kit`, `@galaxia/ui`, `@galaxia/tokens` and `@galaxia/protocol`, and never on the page's
own modules. It is linted, typechecked and tested with the rest of the workspace.
