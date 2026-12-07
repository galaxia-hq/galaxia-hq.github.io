---
title: Executors
---

An executor is an app that runs agents' machine tools: their commands, their file reads, writes and searches, and
their ports. When an agent uses its harness's own tools, such as running a shell command or editing a file, Galaxia
sends the call to an executor, so the tool runs where that executor runs: on this computer, or on another machine that
Galaxia reaches. Each call goes to the executor of the agent's task, or else to the agent's own.

Galaxia's own Executor app is the only executor today. An instance of it is a folder on a machine, where it runs
agents' commands and file tools. Its manifest, `apps/executor/app.toml` in Galaxia's repository, is the reference for
the tools an executor serves:

- **Commands:** `run`, `output`, `input`, `stop` and `stop_agent`.
- **Files:** `read`, `write`, `replace`, `list`, `stat`, `remove`, `move`, `mkdir`, `grep` and `glob`.
- **Ports:** `port`.

## The manifest

An executor is written like any other app (see [Standalone apps with Galaxia agents](standalone-apps.md) and
[Apps inside Galaxia](inside-galaxia.md#the-backend)). An `[executor]` table, which has no keys, declares its role. The
Executor's manifest, cut down:

```toml
name = "executor"
instances = "per-folder"
access = "task"
galaxia = "1.10"

[backend]
command = ["python", "-m", "executor.backend"]

[executor]

[capabilities]
context = true                    # its file_touched records
processes = true                  # its commands run under the machine's supervisor

[[messages]]                      # its note of a background command that ended
kind = "command_ended"
shape = "notice"
line = "{how}: {command} · {result}"
```

The role changes three things:

- **Its tools aren't offered to agents by name.** Galaxia calls them only to run agents' own tools.
- **It may insert `file_touched` records,** with capability `context`: what each call read and changed, in the channel
  of the agent that made it. Chat's file view, the Files app's "changed lately" and `galaxia actors who` show these
  records.
- **Before it changes a file for an agent,** it asks `edits.check`, the same edit guard that the agent's own edit tools
  are held to.

When a background command ends, the Executor tells the agent with its `command_ended`
[message](standalone-apps.md#messages), which Chat draws as a quiet notice, not as the user's message.

## Capabilities

The Executor asks for `processes`, and for `context` for its records. Two more capabilities are for apps that work
with machines. [Access control](standalone-apps.md#access-control) lists every capability.

| Capability | What it lets the app do |
|---|---|
| `processes` | Run processes of its own under its machine's supervisor, which keep running while the app restarts. The Executor starts agents' commands this way, so a command left running in the background survives the Executor's restart. |
| `machines` | Add and remove the machines Galaxia reaches, and reach their ports from here. |
| `agent_files` | Read and change its agents' files, wherever each agent's executor runs. |
