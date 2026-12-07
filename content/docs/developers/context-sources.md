---
title: Context sources
---

(1.5) A context source is a part of an app that the agent layer asks before each model call of a group it is on. What
it answers is stored before the call's context is built, so the agent sees it in that call. It can also be handed what
agents do, as it is stored. A context source has no panel, and it isn't run by the platform: the agent layer starts it,
as a process of the supervisor's, and is its host.

For now, Galaxia runs the context sources of [its own apps](galaxias-own-apps.md) alone. Another app's will run once
the Apps page can grant what a context source asks. Galaxia's File activity app is one: it records which files agents'
calls read and changed, and before each model call it tells the agent when files that the conversation names have
changed on disk.

## The manifest

An app with a context source declares it in its manifest, with the capabilities it needs:

```toml
[context_source]
entry       = "mine.source:Mine"         # a ContextSource subclass, "module:Class" in the app's folder
outputs     = ["environment_update"]     # the event types it puts in
before_call = true                       # asked before each context build that has a conversation
texts       = true                       # given what the conversation says
watches     = ["tool_call"]              # handed these types as they are stored
default     = "on"                       # on in every group unless turned off (Galaxia's own apps alone)

[capabilities]
context = true                           # for `outputs`: they reach agents' context
transcript = true                        # for `texts`
reads = ["tool_call"]                    # for `watches`
```

| Key | Meaning |
|---|---|
| `entry` | The context source: a subclass of `ContextSource`, as `"module:Class"` in the app's folder. Required. |
| `outputs` | The event types it puts in. They need capability `context`. |
| `before_call` | Whether it is asked before each model call that has a conversation. By default, true. |
| `texts` | Whether it is given what the conversation's raw part says. Needs capability `transcript`. By default, false. |
| `watches` | Event types it is handed as they are stored. Each must be a type its capability `reads` names. |
| `default` | `"on"` to be on in every group unless turned off, for Galaxia's own apps alone. By default, `"off"`. |

## Writing one

Context sources are written in Python, with `galaxia_app.context_source`, which uses only the standard library:

```python
from galaxia_app.context_source import ContextSource, run

class Mine(ContextSource):
    def before_call(self, call):         # call.group, .agent, .conversation, .folder, .since, .texts, .reset
        return [...]                     # events: {"type", "id", "payload", "text"?, "properties"?}

    def watched(self, events):           # the `watches` types, in batches, oldest first
        self.galaxia.events.insert([...])

if __name__ == "__main__":
    run(Mine)
```

- **`before_call(call)`** is asked before each model call. `call` has the group, the agent's channel, its
  conversation, its folder, and `since`, when its answer for that conversation was last stored (`None` the first time).
  With `texts`, `call.texts` is what is new in the conversation's raw part since its last ask; it is the whole raw part
  (`call.reset`) on the first ask, and whenever that part was rebuilt, as by a compaction, a build or a message taken
  back. It returns the events to store, of its `outputs` types. They belong to the group, unless they name an agent's
  channel.
- **`watched(events)`** is handed the `watches` types as they are stored, in batches, oldest first.
- **`started()`** and **`stopping()`** are called as it starts and before it stops.
- **`self.galaxia.events`** reaches its host: `insert(events, group)` stores events, checked as its answers are, and
  `query(...)` reads the watched types.
- If it is asked about a conversation it knows nothing of, as after it was restarted, `before_call` raises `NeedReset`:
  nothing is stored, and the next ask gives it the conversation's whole raw part.

## How it is asked

- All of a group's context sources are asked together, and waited for 200 ms at most. One that answers late is asked
  without waiting until it answers in time again, and its answer is stored for the next call.
- An error is skipped, and never fails a model call. Three crashes in a minute turn the source off.
- Its host starts it as `python -m galaxia_app.context_source --folder <app> --entry <module:Class> --socket <path>
  --name <app>`. It serves a Unix socket, each message a line of JSON, with its own protocol, which the module's
  documentation describes.
