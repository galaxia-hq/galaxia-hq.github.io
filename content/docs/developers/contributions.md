---
title: Contributions
---

(1.4) A contribution is something an app adds to Galaxia's own screen, outside any panel: a command in an actor's menu
or in the command palette, a badge on actors' rows, or an item in the top bar. An app declares its contributions in its
manifest, and Galaxia draws them in its own style, much as a VS Code extension declares its `contributes`. The
[screen's apps](the-screens-apps.md) draw them, and the page draws those of the top bar, the tabs, the panels'
frames and the command palette.

An app can have contributions and no panel at all, as an app that only badges actors does. Or it can have them beside
a panel, to give the user a way in from outside it. Either way, its manifest and backend are written as
[Writing an app](writing-an-app.md) describes. This page covers what contributions add.

Contributions only add to Galaxia's UI. A command runs when the user picks it, in a menu, in the command palette or on
a status item, and agents are never offered one as a tool. What a command then does is the app's own code, so it can do
whatever the app's capabilities allow, such as messaging an agent or opening the app's panel at a place.

## What an app declares

```toml
[[commands]]                      # run by its backend, given what it was picked on
name = "tidy"
title = "Tidy the notes"
icon = "sparkle"                  # one of Galaxia's icons, by name
                                  # palette = false: only in the menus that offer it

[[menus]]                         # the command offered in an actor's menu in the list, where `when` holds
command = "tidy"
on = "actor.row"                  # actor.row | actor.pane | task | tab | panel | notice
when = "status == 'idle' && !coordinator"

[[badges]]                        # a mark on actors' rows: badges.set
name = "notes"
title = "Notes about it"

[[status]]                        # an item of the top bar: status.set; pressed, its command runs
name = "kept"
title = "Notes kept"
command = "tidy"
```

| Entry | Keys | What it adds |
|---|---|---|
| `[[commands]]` | `name`, `title`, `icon`, `palette` | A command that the backend runs, given what the user picked it on. `title` is what the user reads, and `icon` one of [Galaxia's icons](#icons). It is listed in the command palette (⌘⇧Space, or Ctrl+Shift+Space elsewhere) unless `palette = false`. |
| `[[menus]]` | `command`, `on`, `when` | One of the app's commands, offered in the menu at the [contribution point](#contribution-points) that `on` names, wherever [`when`](#when-expressions) holds. |
| `[[badges]]` | `name`, `title`, `icon` | A mark on actors' rows, with a value the app sets. |
| `[[status]]` | `name`, `title`, `icon`, `command` | An item in the top bar, with text the app sets. Pressing it runs its command. |

The manifest is checked for these too: commands, badges and status items are each named once; a menu's or a status
item's `command` is one of the app's `[[commands]]`; a command is offered at a point once; a `when` tests only facts its
point has; and an app with `[[commands]]` has a `[backend]`, where their handler runs.

## Running a command, setting badges and status

<div class="langs" markdown>

```python
@galaxia.commands.handle("tidy")
def tidy(target):                       # {"point": "actor.row", "channel": ..., "group": ...}: what it was picked on
    galaxia.status.set("kept", text="4 notes", tip="kept today")                 # the app's own: no instance
    galaxia.at(instance).badges.set("notes", target["channel"], value="4")     # on an agent attached (or, asking
                                                                                # `actors`, any of the group's)
```

```ts
galaxia.commands.handle("tidy", async (target) => {
  // {point: "actor.row", channel, group}: what it was picked on
  await galaxia.status.set("kept", { text: "4 notes", tip: "kept today" }); // the app's own: no instance
  await galaxia.at(instance).badges.set("notes", target.channel, { value: "4" }); // on an agent attached (or, asking
  // `actors`, any of the group's)
});
```

</div>

- **A command** runs in the app's own process, and is given only what the user picked it on: the `target`, whose shape
  depends on the point. The click is the user's consent to tell the app about that one thing. Anything more, such as
  reading that actor's transcript or messaging it, still needs the app's usual capabilities.
- **Its answer** is the app's own. An answer that names a place in the app itself, `{"link": "ag://<app>/<path>"}` (one
  of its `[[links]]`), is opened there, as a click on that link would open it. A command that needs to ask the user
  something more shows its panel there.
- **`badges.set(badge, channel, value, tip)`** is called on an instance, for an agent attached to it, or, with
  capability `actors`, for any agent of the instance's group: a badge says only what the app may reach. Its value is
  16 characters at most. It stays until it is set again or the instance closes, and setting no value takes it off.
- **`status.set(item, text, tip)`** belongs to the app as a whole, with no instance. The item shows once it has text,
  40 characters at most, and setting no text hides it.
- **The panel** has `galaxia.badges.set` and `galaxia.status.set` too.

In a test, `fake.command(name, target)` runs a command as the user picks it, and is refused where the manifest doesn't
offer it. `fake.badges` and `fake.status` are what the app set.

## Contribution points

The places where contributions can appear are Galaxia's own, and fixed. Each is drawn by whatever owns that part of the
screen, and each gives a command picked there a target of its own shape, `{point, ...}` and nothing else:

| Point | Drawn by | A command picked there is given | Facts a `when` may test |
|---|---|---|---|
| `actor.row` | the Sidebar | `channel`, `group` | `status`, `harness`, `coordinator`, `attached` |
| `actor.pane` | Chat | `channel`, `group` | as `actor.row` |
| `task` | the Sidebar | `group`, `task`, `actors` (their channels) | `actors`, `apps` (how many) |
| `tab` | the compositor | `tab`, `actors` (`[{channel, group}]`), `panels` (`[{app, instance, group}]`) | `actors`, `panels` (how many) |
| `panel` | the compositor, on a panel's frame | `app`, `instance`, `group` | `app`, `own` |
| `notice` | Notifications | `app`, `instance`, `notice` | `app`, `own` |
| `palette` | the compositor: every command whose `palette` is true | nothing | none |
| `status` | the compositor: the top bar | `item` | none |

`status`'s values are the words the list uses: `idle`, `running`, `asking`, `error`, `building`, `background`,
`finished`, `closed` and `starting`. `attached` is true when the actor is attached to an instance of the contributing
app, and `own` when the panel or notice is the contributing app's.

## When expressions

A menu's `when` is a small expression of its point's facts:

```text
when   := either ("||" either)*
either := one ("&&" one)*
one    := "!" one | "(" when ")" | fact [op value]
op     := "==" | "!=" | "<" | "<=" | ">" | ">="
value  := 'text' | "text" | a number | true | false
```

- A fact alone holds when it is true, a number other than 0, or text that is not empty.
- `==` and `!=` compare JSON values: a boolean equals only a boolean, and a fact that isn't given equals nothing, so
  `!=` holds of it.
- `<` and the others compare numbers, and are false where either side is not a number.
- An empty `when` always holds.

## Icons

A command, badge or status item may name one of Galaxia's icons: `bell`, `check`, `clock`, `copy`, `eye`, `file`,
`flag`, `folder`, `link`, `list`, `play`, `refresh`, `search`, `send`, `sparkle`, `star`, `tag`, `trash`, `warning` and
`zap`. One that the page doesn't have is drawn as none.

## What a contribution may not do

- A contribution only adds. It never changes, hides or restyles another app's items, and no app draws into another
  app's panel.
- Apps don't define contribution points of their own: the points are Galaxia's alone.
- Each contribution is shown to the user, in words, before the app is installed.

Drawing contributions, and running a command that was picked, is the system tier's work, done by the apps that own each
point. See [Galaxia's own apps](galaxias-own-apps.md).
