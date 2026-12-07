---
title: Contributions
---

A contribution is something an app adds to Galaxia's own screen, outside any panel: a command in an actor's menu or in
the command palette, a badge on actors' rows, or an item in the top bar. An app declares its contributions in its
manifest, much as a VS Code extension declares its `contributes`, and Galaxia draws them in its own style. The
[screen's apps](the-screens-apps.md) draw most of them, and the page draws those in the top bar, the tabs, the panels'
frames and the command palette.

An app can have contributions and no panel at all, such as an app that only badges actors. Or it can have them beside
a panel, to give the user a way in from outside it. Either way, you write its manifest and backend as
[Writing an app](writing-an-app.md) describes. This page covers what contributions add.

Contributions only add to Galaxia's UI. A command runs when the user picks it, in a menu, in the command palette or on
a status item. Agents are never offered a command as a tool. What a command then does is up to the app's code, within
the app's capabilities: it can message an agent or open the app's panel at a place, for example.

## What an app declares

```toml
[[commands]]                      # run by the backend, given what the user picked it on
name = "tidy"
title = "Tidy the notes"
icon = "sparkle"                  # one of Galaxia's icons, by name
                                  # palette = false: only in the menus that offer it

[[menus]]                         # offers the command in an actor's menu in the list, where `when` holds
command = "tidy"
on = "actor.row"                  # actor.row | actor.pane | task | tab | panel | notice
when = "status == 'idle' && !coordinator"

[[badges]]                        # a mark on actors' rows, set with badges.set
name = "notes"
title = "Notes about it"

[[status]]                        # an item in the top bar, set with status.set; pressing it runs the command
name = "kept"
title = "Notes kept"
command = "tidy"
```

| Entry | Keys | What it adds |
|---|---|---|
| `[[commands]]` | `name`, `title`, `icon`, `palette` | A command that the backend runs, given what the user picked it on. `title` is what the user reads, and `icon` is one of [Galaxia's icons](#icons). It is listed in the command palette (⌘⇧Space, or Ctrl+Shift+Space elsewhere) unless `palette = false`. |
| `[[menus]]` | `command`, `on`, `when` | Offers one of the app's commands in the menu at the [contribution point](#contribution-points) that `on` names, wherever [`when`](#when-expressions) holds. |
| `[[badges]]` | `name`, `title`, `icon` | A mark on actors' rows, with a value the app sets. |
| `[[status]]` | `name`, `title`, `icon`, `command` | An item in the top bar, with text the app sets. Pressing it runs its command. |

Galaxia checks these entries in the manifest:

- Each command, badge and status item has a unique name.
- A menu's or status item's `command` is one of the app's `[[commands]]`.
- A command is offered at a point only once.
- A `when` tests only facts its point has.
- An app with `[[commands]]` has a `[backend]`, where their handler runs.

## Running a command, setting badges and status

<div class="langs" markdown>

```python
@galaxia.commands.handle("tidy")
def tidy(target):                       # what it was picked on: {"point": "actor.row", "channel": ..., "group": ...}
    galaxia.status.set("kept", text="4 notes", tip="kept today")                 # the app's own: no instance
    galaxia.at(instance).badges.set("notes", target["channel"], value="4")     # an attached agent (any, with `actors`)
```

```ts
galaxia.commands.handle("tidy", async (target) => {
  // what it was picked on: {point: "actor.row", channel, group}
  await galaxia.status.set("kept", { text: "4 notes", tip: "kept today" }); // the app's own: no instance
  await galaxia.at(instance).badges.set("notes", target.channel, { value: "4" }); // an attached agent (any, with `actors`)
});
```

</div>

- **A command** runs in the app's own process. It is given only what the user picked it on: the `target`, whose shape
  depends on the point. The click is the user's consent to tell the app about that one thing. Anything more, such as
  reading that actor's transcript or messaging it, still needs the app's usual capabilities.
- **A command's return value** can be a link to a place in the app, `{"link": "ag://<app>/<path>"}` (one of its
  `[[links]]`). Galaxia opens it there, as a click on that link would. A command that needs to ask the user something
  more can show its panel there.
- **`badges.set(badge, channel, value, tip)`** is called on an instance. It can badge an agent attached to that
  instance, or, with the capability `actors`, any agent in the instance's group. The value is 16 characters at most.
  A badge stays until it is set again or the instance closes. Setting no value takes it off.
- **`status.set(item, text, tip)`** belongs to the app as a whole, not to an instance. The item shows once it has text,
  40 characters at most. Setting no text hides it.
- **The panel** has `galaxia.badges.set` and `galaxia.status.set` too.

In a test, `fake.command(name, target)` runs a command as if the user picked it, and is refused where the manifest
doesn't offer it. `fake.badges` and `fake.status` hold what the app set.

## Contribution points

Contributions can appear only at these fixed points, which Galaxia defines. Each point is drawn by whatever owns that
part of the screen. A command picked at a point is given a target `{point, ...}` with that point's fields and nothing
else:

| Point | Drawn by | A command picked there is given | Facts a `when` may test |
|---|---|---|---|
| `actor.row` | the Sidebar | `channel`, `group` | `status`, `harness`, `coordinator`, `attached` |
| `actor.pane` | Chat | `channel`, `group` | as `actor.row` |
| `task` | the Sidebar | `group`, `task`, `actors` (their channels) | `actors`, `apps` (how many) |
| `tab` | the page | `tab`, `actors` (`[{channel, group}]`), `panels` (`[{app, instance, group}]`) | `actors`, `panels` (how many) |
| `panel` | the page, on a panel's frame | `app`, `instance`, `group` | `app`, `own` |
| `notice` | Notifications | `app`, `instance`, `notice` | `app`, `own` |
| `palette` | the page: every command whose `palette` is true | nothing | none |
| `status` | the page: the top bar | `item` | none |

`status`'s values are the words the list uses: `idle`, `running`, `asking`, `error`, `building`, `background`,
`finished`, `closed` and `starting`. `attached` is true when the actor is attached to an instance of the contributing
app, and `own` when the panel or notice belongs to the contributing app.

## When expressions

A menu's `when` is a small expression over its point's facts:

```text
when   := either ("||" either)*
either := one ("&&" one)*
one    := "!" one | "(" when ")" | fact [op value]
op     := "==" | "!=" | "<" | "<=" | ">" | ">="
value  := 'text' | "text" | a number | true | false
```

- A fact alone holds when it is true, a number other than 0, or text that is not empty.
- `==` and `!=` compare JSON values. A boolean equals only a boolean, and a fact that isn't given equals nothing, so
  `!=` holds for it.
- `<` and the other comparisons compare numbers, and are false where either side is not a number.
- An empty `when` always holds.

## Icons

A command, badge or status item may name one of Galaxia's icons: `bell`, `check`, `clock`, `copy`, `eye`, `file`,
`flag`, `folder`, `link`, `list`, `play`, `refresh`, `search`, `send`, `sparkle`, `star`, `tag`, `trash`, `warning` and
`zap`. Any other name draws no icon.

## What a contribution may not do

- A contribution only adds. It never changes, hides or restyles another app's items, and no app draws into another
  app's panel.
- Apps can't define contribution points of their own.
- The user is shown each contribution, in words, before the app is installed.

The apps that draw contribution points, and run the commands the user picks there, use the system tier's
`contributions` capability. See [The system tier](galaxias-own-apps.md#the-system-tier).
