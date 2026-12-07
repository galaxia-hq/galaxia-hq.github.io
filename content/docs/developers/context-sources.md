---
title: Context sources
---

A context source is a part of an app that Galaxia asks before each model call in a group where the source is on. Its
answer is stored before the call's context is built, so the agent sees it in that call. A context source can also be
handed agents' events as they are stored. It has no panel, and it isn't the app's backend: Galaxia's agent service runs
it as a process of its own and is its **host**.

Galaxia currently runs only the context sources of [its own apps](galaxias-own-apps.md). Other apps' context sources
aren't run yet, because the Apps page can't grant what they ask for. Galaxia's File activity app has one: it records
which files agents' calls read and changed, and before each model call it tells the agent when files that the
conversation names have changed on disk.

## The manifest

An app declares its context source in its manifest, with the capabilities it needs:

```toml
[context_source]
entry       = "mine.source:Mine"
outputs     = ["environment_update"]
before_call = true
texts       = true
watches     = ["tool_call"]
default     = "on"

[capabilities]
context = true                           # for `outputs`
transcript = true                        # for `texts`
reads = ["tool_call"]                    # for `watches`
```

| Key | Meaning |
|---|---|
| `entry` | The context source: a subclass of `ContextSource`, as `"module:Class"` in the app's folder. Required. |
| `outputs` | The event types it puts in. They reach agents' context, so they need capability `context`. |
| `before_call` | Whether it is asked before each model call that has a conversation. By default, true. |
| `texts` | Whether it is given the text of the conversation's raw part: the messages the model is sent word for word, rather than summarized. Needs capability `transcript`. By default, false. |
| `watches` | Event types it is handed as they are stored. Each must be a type that its capability `reads` names. |
| `default` | `"on"` to be on in every group unless turned off. Only Galaxia's own apps can use it. By default, `"off"`. |

## Writing one

A context source is written in Python, with `galaxia_app.context_source`, which uses only the standard library:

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

- **`before_call(call)`** is called before each model call. `call` has the group, the agent's channel, its
  conversation, its folder, and `since`: when the source's answer for that conversation was last stored, or `None` the
  first time. With `texts`, `call.texts` is what is new in the conversation's raw part since the last call. On the
  first call, and whenever that part was rebuilt (by a compaction, a build or a message taken back), it is the whole
  raw part, and `call.reset` is set. `before_call` returns the events to store, of its `outputs` types. They belong to
  the group, unless they name an agent's channel.
- **`watched(events)`** is handed the `watches` types as they are stored, in batches, oldest first.
- **`started()`** and **`stopping()`** are called as it starts and before it stops.
- **`self.galaxia.events`** reaches its host: `insert(events, group)` stores events, checked as its answers are, and
  `query(...)` reads the watched types.
- If `before_call` is asked about a conversation it knows nothing of, as after a restart, it raises `NeedReset`.
  Nothing is stored, and the next call gives it the conversation's whole raw part.

## How it is asked

- All of a group's context sources are asked together, and waited for 200 ms at most. A source that answers late is
  then asked without waiting, until it answers in time again, and its late answer is stored for the next call.
- An error is skipped, and never fails a model call. Three crashes in a minute turn the source off.
- The host starts it as `python -m galaxia_app.context_source --folder <app> --entry <module:Class> --socket <path>
  --name <app>`. It serves a Unix socket, with one JSON message per line. The module's documentation describes this
  protocol.
