---
title: Executors
---

(1.6) An executor is an app that runs agents' machine tools: their commands, their file reads, writes and searches,
and their ports. When an agent uses its harness's own tools, such as running a shell command or editing a file, the
harness's translation sends the call to an executor, so the tool runs where that executor runs: on this computer, or
on another machine that Galaxia reaches. Each call goes to the executor of the agent's task, or else to the agent's own.

Galaxia's own Executor app is the one executor today. An instance of it is a folder on a machine, and it runs agents'
commands and file tools there. Its manifest, `apps/executor/app.toml` in Galaxia's repository, is the reference for
the tools an executor serves: `run`, `output`, `input`, `stop` and `stop_agent` for commands; `read`, `write`,
`replace`, `list`, `stat`, `remove`, `move`, `mkdir`, `grep` and `glob` for files; and `port`.

## The manifest

An executor is written as [Writing an app](writing-an-app.md) describes, with its role declared by an `[executor]`
table, which has no keys:

```toml
name = "executor"
instances = "per-folder"
access = "task"
galaxia = "1.10"

[backend]
command = ["python", "-m", "executor.backend"]

[executor]                        # its role: its tools serve agents' own machine tools

[capabilities]
context = true                    # its file_touched records, in the calling agent's channel
processes = true                  # its commands run under the machine's supervisor

[[messages]]                      # its note of a background command that ended
kind = "command_ended"
shape = "notice"
line = "{how}: {command} · {result}"
```

What the role changes:

- **Its tools are offered to no agent by name.** Only the harnesses' translations call them.
- **It may insert `file_touched` records,** with capability `context`: what each of its calls read and changed, in the
  channel of the agent that called it. These are what Chat's file view, the Files app's "changed lately" and
  `galaxia actors who` show.
- **Before it changes a file for an agent,** it asks `edits.check`, the same edit guard the agent's own edit tools are
  held to.

## The capabilities that came with executors

Protocol 1.6 added three capabilities for apps that work with machines. The Executor asks for `processes`, along with
`context` for its records.

| Capability | What it lets the app do |
|---|---|
| `processes` | Run processes of its own under its machine's supervisor, which keep running while the app restarts. The Executor starts agents' commands this way, so a command left running in the background survives the app's restart. |
| `machines` | Add and remove the machines Galaxia reaches, and reach their ports from here. |
| `agent_files` | Read and change its agents' files, wherever each agent's executor runs. |

When a background command ends, the Executor tells the agent with a note that is kept as one of its own
[messages](writing-an-app.md#messages), so Chat draws it as a quiet notice rather than as the user's message.
