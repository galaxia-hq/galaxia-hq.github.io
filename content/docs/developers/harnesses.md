---
title: Harnesses
---

This page is for developers who work on how Galaxia runs coding agents, or who want it to run another one.

## What a harness is

A *harness* is a coding agent's own program, such as Claude Code or Codex. It sends the conversation to a model, runs
the tools the model calls, and keeps its own files for each session. Galaxia doesn't replace it. Galaxia starts it,
puts ag, its context manager, between the harness and its model, and records what each session does.

Galaxia comes with five harnesses:

| Harness | Name in Galaxia | Folder | Connected to ag by | What a session is to it |
|---|---|---|---|---|
| Claude Code | `claude` | `claude/` | a proxy | a session |
| Codex | `codex` | `codex/` | a proxy | a thread |
| Antigravity | `antigravity` | `agy/` | a proxy | a conversation |
| OpenCode | `opencode` | `opencode/` | a plugin | a session |
| Pi | `pi` | `pi/` | a plugin | a session |

The folders are in `galaxia/agents/execution/harnesses/`. Antigravity's folder is named after its command, `agy`.
Everywhere else, including every record, the harness is named `antigravity`.

A harness is connected to ag in one of two ways:

- **A proxy** (Claude Code, Codex, Antigravity). The launch points the harness's API base URL at a hook server,
  starting one if none is running for that upstream API. The hook server runs ag on every model call before passing
  it on. The URL's path names the session's group (`/h/<group>/`). Each harness takes the URL its own way:
    - Claude Code: `ANTHROPIC_BASE_URL`.
    - Codex: its active provider's `base_url`, set with `-c`.
    - Antigravity: `GOOGLE_GEMINI_BASE_URL`, with `--settings` telling agy to call the Gemini API itself.
- **A plugin** (OpenCode, Pi). ag runs inside the harness as a TypeScript plugin, with no hook server. Pi loads it
  with `-e`, unless the package is already installed in Pi, and takes the group as `--ag-gatherer NAME`. OpenCode
  gets the plugin through `OPENCODE_CONFIG_CONTENT`, and the group as the plugin's `gatherer` option.

ag adds its own messages to what the model sees, and counts tokens to keep the context under its limit. Harnesses
differ in both:

| Harness | ag's own messages arrive as | Turned off in the harness | Token counts |
|---|---|---|---|
| Claude Code | system messages, or reminders in the user's turn (`system_messages`) | nothing | Anthropic's `count_tokens` |
| Codex | developer messages (user messages with `GALAXIA_CODEX_ROLE=user`) | nothing | OpenAI's `input_tokens` |
| Antigravity | user messages in agy's `<SYSTEM_MESSAGE>` wrapper | nothing (ag builds the answer to its compaction calls) | Gemini's `countTokens` |
| OpenCode | a synthetic user message | auto-compaction and tool-output pruning | ag's tokenizer, scaled by how far each call's reported input tokens ran over it |
| Pi | a hidden custom message | Pi's compaction | ag's tokenizer, scaled the same way |

Where a provider counts tokens, its count of each call's events replaces ag's tokenizer.

## How Galaxia treats a harness

Every fact Galaxia learns about a harness session becomes an event in the group's log. The harness's integration
inserts the events, and the rest of Galaxia reads only events. The principles:

- **One store.** What the model was sent, its replies, the harness's side calls and what the harness's own session
  file says all become events. ag keeps its own tables only for its own work: reads, made items, preambles, polls,
  claims and withdrawn events. Withdrawn events are ag's because a withdrawn event changes what a read sees.
- **Two families of events.** *Conversation events* are what the model is sent: the six types a policy reads.
  *Harness events*, also called records, are everything else. No policy groups them, so they never reach a context.
- **Harness facts stand apart from ag.** What is true of a harness without ag, such as what each call is or what each
  tool does, lives in the harness's folder and imports nothing from ag.
- **The integration writes, everything else reads.** No other part of Galaxia reads a harness's files or parses its
  text.
- **Rules carry their version.** Each model call records the harness version that made it (`model_call`'s
  `version`), and the tests keep recorded fixtures for each harness version (see [Testing a harness](#testing-a-harness)).

### The layers

| Layer | Where | What it holds | What it may import |
|---|---|---|---|
| Harness rules | each harness folder's part modules (`info.py`, `transcript.py`, `record.py` and the rest) | facts true without ag: what each call is, which text is the harness's own, what each tool does | the standard library, Galaxia's core and utility libraries, the agent layer's model and settings, and the harness package itself; never ag (`tests/context/test_harness_kit.py` checks this) |
| ag integration | each folder's `adaptor.py` and `hook.py`, or the TypeScript plugin for OpenCode and Pi; the shared hook base in `galaxia/agents/execution/model_calls/` | event ids, the context turned back into messages (`to_messages`), the hook's flow (`ProxyHook`), the records it inserts | the harness rules, ag |
| Policy binding | attributes of the harness's adaptor | which event type each `Kind` becomes (`event_types`, `other`), `outputs`, `accepts`, `properties`, `event_properties` | ag |
| Readers | the agent layer and the platform | read events, draw them, send actions | the harness classes, through the registry |

## The harness folder

Everything Galaxia knows about the harnesses is in one package, with one folder and one class per harness:

```text
galaxia/agents/execution/harnesses/
  base.py           the parts' base classes, Harness, and what reading returns: Call, Part (of a Kind),
                    ToolCall, ToolResult, and a Follower's Facts
  contract.py       the plugin contract: HarnessPlugin and each part's Protocol (VERSION)
  registry.py       one plugin per harness and process: built-in ones by name, your own by its settings' class
  launching.py      the launch path (Run, Launch, launch), for agents Galaxia starts and `galaxia <harness>` alike
  records.py        the records a hook inserts (model_call, reply_part, ...)
  session_files.py  the session-file watcher
  stub/             the stub harness, used in every harness's place when GALAXIA_STUB_HARNESS is set
  claude/           one folder per harness:
    __init__.py       its class, combining its parts
    info.py, launcher.py, terminal.py, transcript.py, record.py, calls.py, files.py, machine.py
                      its parts, one module each (see the table below)
    adaptor.py        its calls as ag's events (to_events), and the context back as its calls (to_messages)
    hook.py           ag as its hook in a hook server, counting tokens as its provider does
    mark.svg          its mark
    tests/            recordings: runs (chat_runs/), runs with Esc (esc_runs/), and the screens its terminal
                      drew as it started (menus/)
  pi/, opencode/    a TypeScript plugin in place of adaptor.py and hook.py: adaptor.ts, to_events.ts,
                    to_messages.ts, context_manager.ts, and the setup.ts the harness loads
```

A few shared pieces live elsewhere:

- `galaxia/agents/execution/model_calls/` holds what every model call goes through: the relays the launches start
  (`relays.py`, one per harness kind and upstream), the hooks' base (`hook.py`, `turn.py`), the adaptor contract
  (`adaptor.py`, `adaptor.ts`) and the plugins' calls (`call.ts`, `recording.ts`, `measured.ts`, `reach.ts`).
- `galaxia/utils/files/shell.py` works out which files a shell command reads and writes, from the command's text.
- `galaxia/utils/terminal/screen.py` rebuilds a terminal's screen from its output. Each harness's `box` uses it to
  tell whether its message box is empty and has the keys.

## The Harness class

A harness is one *plugin*: its `info` (plain data) and up to seven *parts*. Each part is a module of the harness's
folder, with a base class in `base.py` that holds the common behavior, so a harness writes only what differs:

| Part | What it covers | Module | Base class | Used by |
|---|---|---|---|---|
| launcher | how it is started: its arguments, environment, models and settings | `launcher.py` | `LauncherBase` | the runtime |
| terminal | its screen and keys: its message box, menus, permission prompts, answers, rename command, headless messages | `terminal.py` | `TerminalBase` | the runtime's drivers |
| transcript | its model-call format: which requests are the conversation, the conversation read into parts, titles, recaps, derived facts | `transcript.py` | `TranscriptBase` | the hook server, the view, the agent's state |
| record | its own files of a session: where it keeps one, following it, its hooks' reports, renaming, saving memory files | `record.py` | `RecordBase` | the hook server, the runtime, coordination |
| calls | its context-management side: its adaptor, its hook, its hook servers | `calls.py` | `CallsBase` | the context side |
| files | its file-editing tools, its own folders, the edit guard's paths | `files.py` | `FilesBase` | file activity, the edit guard, the view |
| machine | its own machine tools (shell, files), run by an executor app instead of by the harness | `machine.py` | `MachineBase` | the runtime, the hook relay |

The info part, `info.py` on `InfoBase`, says what the harness is: its name, label and flags, and how its terminal
words a stop and its asks. `Harness` combines every base:

```python
class Harness(LauncherBase, TerminalBase, RecordBase, TranscriptBase, FilesBase, CallsBase, MachineBase, InfoBase, ABC):
    """One harness's rules. Subclasses implement `items` and `read`; `call` says what a request is."""
```

A harness's class, in its folder's `__init__.py`, combines its own part classes with `Harness`:

```python
class Claude(ClaudeLauncher, ClaudeTerminal, ClaudeRecord, ClaudeTranscript, ClaudeFiles, ClaudeCalls, ClaudeMachine,
             ClaudeInfo, Harness):
    """Claude Code: its parts together, each of its own module."""
```

`name` is the harness's name in Galaxia and ag. `label` is the name people see.

Parts may be absent. A harness that runs in no terminal here has no `terminal` part. Pi and OpenCode, whose context
manager runs inside them, have no `calls` part. A harness whose machine tools can't go to an executor (Antigravity,
OpenCode and Pi) has no `machine` part, and its `machine_route` is `None`. Readers go by the flags in `info`, never by
probing for methods. `contract.py` defines each part as a `Protocol`, and its `VERSION` changes whenever the contract
does.

The package offers the harnesses to the rest of Galaxia through a few names:

| Name | What it gives |
|---|---|
| `harnesses.get("claude")` | a harness's class instance: all its parts' members together |
| `registry.get("claude")` | its plugin: `info` (a `HarnessInfo`) and its parts, `None` for a part it doesn't have |
| `harnesses.HARNESSES` | every built-in harness, by name, in the order people are offered them |
| `harnesses.runnable()` | the names of the harnesses a session can be started on in a terminal |
| `harnesses.DEFAULT` | the harness of a session that names none |

### Reading what a harness sends

A harness's rules read what it sends at three levels:

1. **The model call.** `call(method, path, headers, body)` says what one request is (a `Call`): the session's own
   turn, a subagent's, or one of the harness's side calls. It returns `None` when the request is not a model call.
2. **Its pieces.** `items(history)` splits the conversation into pieces, each one thing said, as the harness sent it.
   `read(items)` reads each piece as a `Part` of some `Kind`: the user's words, the model's, or one of the harness's
   own notes. It takes the whole list, because what a piece is may depend on its neighbors.
3. **Its tool calls.** `read` fills these in on the part: a `ToolCall` (its tool, its input, the `Action` it takes,
   the files it names, what it asks the user) or a `ToolResult` (its call, its output, the background task it started
   or ended).

A subclass mostly lists its rules as tables of openings, whole texts and tools, and writes its own functions only
where its format needs them. The main members, grouped by what they do:

```python
class Harness(...):
    name = "claude"; label = "Claude Code"

    # Level 1: one model call
    def call(self, method, path, headers, body) -> Optional[Call]: ...   # None: not a model call
    def title(self, reply: List[Part]) -> Optional[str]: ...             # default: the reply's words
    def recap(self, reply: List[Part]) -> Optional[str]: ...             # default: the reply's words

    # Levels 2 and 3: its pieces, and the tool calls among them
    @abstractmethod
    def items(self, history: list) -> list: ...
    @abstractmethod
    def read(self, items: list) -> List[Part]: ...
    def read_one(self, payload, kind=None) -> List[Part]: ...            # one stored piece, neighbors unknown
    def words(self, text: str) -> tuple: ...                             # (Kind, the user's words as typed)

    # Its own record of a session
    def record_path(self, session, cwd=None, config=None) -> Optional[str]: ...
    def follower(self, path) -> Optional[Follower]: ...

    # What its calls and answers say besides the conversation
    asks_recorded = False                                                # Codex: True, its record has them
    def derived(self, parts, at, history=None) -> List[Fact]: ...
```

The members for running in a terminal are in [Running in a terminal and answering it](#running-in-a-terminal-and-answering-it).

`words(text)` is for readers that have only an event's text, not its payload, such as the History outline and the
agent list. It returns the `Kind` and the user's words without the harness's wrappers. By default it returns the text
unchanged.

`read_one(payload, kind)` reads one stored piece without its neighbors. `kind` is the `Kind` the piece was read as
when it was stored. This matters where neighbors decide what a piece is, such as Claude Code's bare skill instructions
after the call that loaded them.

Galaxia records which harness made each call (`model_call`'s `harness`), so a harness never has to tell its own calls
from others'.

### Calls, parts and tool calls

`Call(kind, session, cwd, version, history, own, detail)` describes one model call:

| Field | What it holds |
|---|---|
| `kind` | a `CallKind`: `TURN` (the session's own turn), `SUBAGENT`, `SUGGESTION` (what the user might type next), `RECAP`, `TITLE`, `COMPACTION` (the harness asking for a summary of its history) or `OTHER` |
| `session` | the session it belongs to; `None` when it names none |
| `cwd` | the working directory it states |
| `version` | the harness's version; `None` when not given |
| `history` | the conversation so far |
| `own` | what the call adds to the conversation for its purpose, such as a suggestion's prompt or a compaction's instruction; `[]` for a turn |
| `detail` | anything else the harness says about it |

The version comes from the harness's User-Agent header: `claude-cli/<v>` for Claude Code. For Codex, it is
`codex-tui/<v>` from its terminal, `codex_exec/<v>` from `codex exec`, and `codex_galaxia/<v>` from its app server
when Galaxia drives it.

`Part(kind, role, text, words, tool, result, cwd, opaque, detail, attachment)` is one piece of a conversation, read:

| Field | What it holds |
|---|---|
| `kind` | its `Kind` |
| `role` | the role it was sent in |
| `text` | what the model reads of it; `None` when there is nothing to read, such as encrypted reasoning |
| `words` | the user's own words in it, unwrapped (`! ls`, `/greet Bob`, a message sent mid-turn); otherwise `None` |
| `tool`, `result` | its `ToolCall` or `ToolResult`, for a tool call or a result |
| `cwd` | the working directory, for a piece that states it |
| `opaque` | whether it is an opaque blob, such as encrypted reasoning |
| `attachment` | what it is when it is an attached file (`"image"`, `"document"`); its `text` then only names it |
| `detail` | what a kind says besides its words (below) |

What `detail` holds depends on the kind:

| Kind | `detail` |
|---|---|
| `REASONING` | `thinking`: its words as a reader sees them (`""` when encrypted) |
| `SKILL` | `name`, `args`, `instructions`; `call`, the id of the tool call that loaded it |
| `AGENT_REPORT` | `from` (the subagent's id or path), `text` (its report) |
| `PEER_MESSAGE` | `name` (who sent it), `text` |
| `LOCAL_COMMAND` | `name`: the command as typed (`"/context"`) |
| `COMMAND_OUTPUT` | `text`: what it printed |
| `TASK_NOTICE` | `notices`: `[{id, status, event, ended, waiting}]` |
| any kind | `loaded`: the files whose lines the note gives the agent |

`ToolCall(id, name, input, action, paths, ask, calls, view, server)` is a tool call:

| Field | What it holds |
|---|---|
| `id`, `name`, `input` | its id, its tool, its input (an object, or a string as the harness gave it) |
| `action` | what it does, an `Action` |
| `paths` | the files it names |
| `ask` | when it asks the user and the turn waits, what it asks: `{kind: "question", questions: [{id, header, question, multiSelect, options: [{label, description}]}]}` or `{kind: "plan", plan}` (`plan` is `None` when the call carries none) |
| `calls` | for a call that runs a script calling other tools (Codex's code mode), those calls in the order written |
| `view` | how it is shown, whichever harness made it: a `Shape` and its fields |
| `server` | whether the model's provider ran the tool itself (Claude Code's web search) rather than the harness |

`ToolResult(call_id, error, output, task, shown, exit, took)` is a tool's result: its call's id, whether it is an
error, and its output as a reader sees it. `task` is set when the result says a background task started, resumed or
stopped: `{id, kind, how, output, label}`, where `kind` is `command`, `agent`, `monitor` or `workflow`, `how` is
`"started"` or `"stopped"`, and `output` is the file the task writes to. Where the harness wraps the output in lines of
its own about the run, `shown` is the output without them, `exit` the exit code they give, and `took` how long they say
it ran.

### Kinds

A `Kind` says what a piece of a conversation is. The first four are the user's own words (`USERS`). `AGENT`,
`REASONING` and `TOOL_CALL` are the model's turn (`MODELS`). Every other kind is the harness's own text, sent in the
user's name or as a system message.

| Kind | Claude Code | Codex |
|---|---|---|
| `USER`, `USER_COMMAND` | the user's words; a typed command such as `! ls` or `/greet Bob` | the user's words |
| `MID_TURN` | words written while the turn ran, sent into it | none |
| `ASK_REPLY` | none | `<send_user_message_question_reply>` |
| `AGENT`, `REASONING`, `TOOL_CALL`, `TOOL_RESULT` | its blocks | its items |
| `ENVIRONMENT` | `<system-reminder>`, a system-role message | `<environment_context>`, AGENTS.md, developer messages |
| `COMMAND_PROMPT` | the prompt a typed `/name` expands to | none |
| `LOCAL_COMMAND` | `/context`, `/mcp`: commands Claude Code runs itself | none |
| `COMMAND_OUTPUT` | `<bash-stdout>`, `<local-command-stdout>`, the report of `/context` | `<user_shell_command>` |
| `ATTACHMENT_NOTE` | its note on an attachment, such as an image shrunk to fit | none |
| `INTERRUPT` | its note that the user stopped the turn | `<turn_aborted>` |
| `SKILL` | a skill's instructions, loaded | `<skill>` |
| `AGENT_REPORT`, `PEER_MESSAGE` | a subagent's report, handed back; another session's message | `agent_message` items (`FINAL_ANSWER`, or any other) |
| `TASK_NOTICE`, `RETRY_NOTE` | `<task-notification>`; its notes after a response went wrong | none |
| `HOOK_FEEDBACK` | "Stop hook feedback:" and the like | `<hook_prompt` |
| `TOOL_NOTICE` | "Tool loaded."; tools added or removed (a system-role `tool_addition`) | `additional_tools` |
| `COMPACTION_SUMMARY`, `COMPACTION_REPEAT` | its summary, which may follow its line saying that content others wrote is in it; and what it sends again with the summary | its compaction item, or, when it compacted locally with a provider other than OpenAI, a user message opening with `LOCAL_SUMMARY`; and what precedes it |
| `OTHER` | anything else of its own | anything else |

The adaptors map kinds to event types: the user's kinds become `user_message`, the model's kinds their own types, and
every other kind `context`. A policy that wants, for example, skills or interrupts as types of their own can subclass
the adaptor and change its `event_types`.

### Actions and shapes

An `Action` says what a tool call does: `READ`, `EDIT` (changes or writes files), `SHELL`, `SEARCH` (searches or
lists files), `WEB`, `SKILL`, `DELEGATE` (starts or messages a subagent), `ASK` (asks the user, and the turn waits for
the answer), `TASK` (watches, waits on or stops a background task), `PUBLISH` (publishes the work for others to see,
such as Claude Code's Artifact tool) or `OTHER`.

Each harness also reads its tools' input into a *view* (`ToolCall.view`), so readers can show any harness's tool
calls the same way. A view has a `shape` and that shape's fields:

| Shape | Fields |
|---|---|
| `read` | `path`; `offset` (its first line, from 1; `None`: from the top) |
| `write` | `path`; `content` (the file's whole new text) |
| `edit` | `path`; `edits` (`[{old, new}]`, `old` empty for inserted text); `all` (every match replaced); `lang` (its language, where its path doesn't say) |
| `patch` | `patch` (a patch's text, `*** Update File: <path>` before each file's hunks) |
| `shell` | `command` (as a shell reads it); `cwd` (`None`: the session's directory); `background` |
| `search` | `pattern`; `path` (`None`: the session's directory); `glob`; `finds` (`"lines"` or `"files"`) |
| `web` | `query`, or `url` |
| `agent` | `name` (a type, a role, a task's name; `None` when none is given) |
| `todo` | `items` (`[{content or step, status}]`) |
| `skill` | `name`; `args` |
| `ask` | nothing more: `ToolCall.ask` has what it asks |
| `script` | `code`; `lang` (`ToolCall.calls` has the tools it calls) |
| `other` | anything else |

Every view has a `title`, the tool's name as people know it, such as "Bash" or "Update". It may also have `arg` (the
argument shown beside the title, where the shape's own fields don't cover it), `description` (what the call is for,
in the agent's words) and `label` (the call in one line, where the harness words it better than its shape).

Three more members help readers show tool calls:

- `_tool_output(text)` takes the harness's own lines about the run off a tool's output and returns the output, the
  exit code and how long it ran (`ToolResult.shown`, `exit`, `took`).
- `spawned(call, output)` says which subagent a call started: `{id, name, later}`, or `None`.
- `script_results(call, result)` splits a script's tool calls into separate calls, with their results.

### Following the harness's own record

Besides what it sends its model, a harness keeps its own record of each session, a line for each thing as it happens.
Much of it appears in no model call: a message typed while the agent works, a question answered or dismissed in the
terminal, Esc, a call given up on.

- `record_path(session, cwd, config)` finds the file that holds the harness's record of a session. `cwd` is where the
  session runs, and `config` is the harness's own folder for the session.
- `follower(path)` returns a `Follower` that reads the record from its start as it grows.

A `Follower` gives the facts the record says:

- `take(line, at)` returns the `Fact`s one line says. It keeps whatever it needs between lines, such as the queue, the
  open questions or the current turn. `wanted(line)` lets it skip lines not worth parsing.
- `due(now)` returns the facts that only time decides. For Claude Code, an asking call's result with nothing after it
  for a second counts as answered, because Esc writes its note at once. For Codex, a subagent's report is due once the
  subagent's own rollout has it.

`follow(path, follower, offset)` reads the whole lines past `offset` and returns `(facts, offset)`. A line still being
written is read on the next call. Each line is identified by its offset and a checksum of its bytes
(`<offset>.<crc32>`), so reading a line again gives the same fact, and a rewritten file gives new ones. The follower is
an object, not a function, because facts depend on earlier lines: which queued message a dequeue sends, or which turn
a question was asked in.

A record that is not a file of lines is read by the follower itself. Antigravity's record is a SQLite database whose
rows change in place, so its follower sets `database = True` and implements `read_on`, `stamp` and `anew`.

### Running in a terminal and answering it

- `command(...)` returns the harness's arguments for a session in a terminal. Its parameters are `resume` (a session
  it ran before), `model` (`None` for its default), `permission_mode` (what it may do without asking: `"auto"`,
  `"acceptEdits"`, `"plan"` or `"bypassPermissions"`, as Claude Code names them), `fullscreen`, `instructions` (added
  to its system prompt for this run) and `cwd`. The first message follows them, after `--` by default
  (`first_prompt`).
- `trust(cwd, env)` lets the harness start in a folder without first asking whether to trust it. For Codex this is an
  option for the run. For Claude Code it is an entry in its settings file, written under its own lock. Set
  `[agents] trust_folders = false` in the home's settings to keep the harnesses asking.
- `models(env)` lists the models a new session can use, as the harness lists them (for Codex, its catalog):
  `{"models": [{slug, name, description}], "default": ...}`.
- `answer_keys(ask, choice)` gives the keys that answer a question or plan the harness asks in its terminal.
  `answer_expected(ask, choice)` gives what the harness then records as the answer, and `answer_summary(ask, choice)`
  the answer in one line, such as "Which color? → Blue · Which pets? → Cat, Fish". Each harness describes its dialogs
  beside these rules, for example `PLAN_KEYS` in Claude Code's and Codex's `terminal.py`.

A session's name is kept in the harness's own store:

- `rename(session, name, record, env)` names the session where the harness's session list, and its next run, read it.
  For Claude Code, that is a `custom-title` line added to its record, as its own `/rename` adds. For Codex, it is
  `thread/name/set` sent through its app server (`codex app-server`), as its own `/rename` sends.
- `rename_command(name)` is what to submit in the harness's terminal so that a running session holds the name too:
  `/rename <name>` for both.

A running harness doesn't see a name set from outside. A running Claude Code writes the name it holds back into its
record as the record grows, so a line added beside it lasts only until then. A Codex that Galaxia runs uses only its
own app server (`--no-daemon`), so only its terminal's `/rename` reaches it. So when a person names an agent, Galaxia
records a `name` event by `"user"`, calls `rename`, and types the harness's `/rename` into its terminal once its turn
is over. Typed mid-turn, the Enter could land on a permission prompt.

## The events a harness records

### Conversation events

Conversation events are the six types a policy builds a context from: `user_message`, `agent_message`, `tool_call`,
`tool_output`, `context` and `agent_reasoning`. Besides its payload, each carries what the harness's rules read of it,
as properties:

| Property | What it holds |
|---|---|
| `kind` | its `Kind` |
| `words` | the user's words as they typed them |
| `action` | a tool call's `Action` (`"edit"` for a call that changes files) |
| `call_id` | a call's id, the id of the call a result answers, or the call that loaded a skill's instructions |

The adaptor declares them in its `event_properties`, and the adaptor's calls refuse any other property. The server
declares each property on the event's type, as optional, the first time it sees it, so no policy has to declare them.
None is part of an event's identity.

### Records of each model call

A proxy hook inserts these records into the session's channel with the server's `insert`:

| Type | Properties | Payload | Id |
|---|---|---|---|
| `model_call` | `read_id` | `kind` (a `CallKind`), `harness`, `version`; `run` (the harness run it came from, where known); `session` (the harness's own session id, where that isn't the channel); `derives` (the hook records derived facts, below); `source` on Codex's side calls | new each time |
| `reply_part` | `answer_id` | the conversation event the part will become: `type`, `payload`, `text`, `properties` | the answer's id and the part's place in it |
| `reply_end` | `answer_id`, `read_id` | `stop` (why it stopped: `end_turn`, `tool_use`, ...); `began`, when the answer began to come back | the answer's id |
| `call_failed` | `read_id` | `status`, the endpoint's HTTP status (499: the harness hung up); `error` | its read |
| `recap` | | `text`: the harness's recap of the session, in its words | new each time |
| `name` | | `text`, `by` | new each time |
| `session_file` | | the harness, and the path of the record being followed | |

A turn's `model_call` is stored as soon as the call comes in, before ag's read for it begins, so readers know at once
that the harness has begun its turn.

These types need no declaration: the store registers a type the first time it sees it. A policy loads only the types
it groups, so it never sees records unless it groups one of them.

Pi's and OpenCode's plugins record the same way (`model_calls/recording.ts`): each call as a `model_call` with their
harness's name, and each answer as its `reply_part`s and `reply_end`, in the records lane.

### Facts from the harness's own record

The session-file watcher, `SessionFiles` in `session_files.py`, follows each session's record. The proxy hook runs it
on every call of a session: for Claude Code, every call with its session id; for Codex, the thread's own turns. The
watcher:

1. Finds the record (`record_path`), using where the session runs and the harness's own folder for the run.
2. Records that it follows it (`session_file`).
3. Reads the record every 0.25 s while it changes, and inserts each fact as an event of the session.
4. Stops following a record that has been unchanged for an hour, until the session's next call, which reads on from
   where it stopped.

If the record isn't there yet, the watcher looks for it every 0.5 s for 30 s, then again on the next call. A harness
may write its record only once its first call is under way (`claude -p` does), and a run refused at that call writes
none.

The facts go into a lane of their own beside the session's (`insert` with `"lane": "records"`), so they never wait
behind a read that ag's server is still answering for the session.

A hook server that starts reads each record from its start, and the server stores nothing twice: a fact's id is its
line, `<type>:<file>:<offset>.<crc32>`. A rewritten file therefore has new ids.

A hook server lists the records it follows in `<home>/run/hook_servers/followed/<port>.json`. When it starts again on
the same port, it follows them again at once, each from its start, except those unchanged for an hour. A turn the
restart broke (Claude Code's "API Error: Connection lost mid-response") is then seen right away, not at the session's
next call.

Hook servers are shared by runs. So that the hook can find a record, the launcher puts the harness's own folder in
the hook server's URL when the run sets one: `/c/<folder, base64url>/`, after `/r/<run>/`. That folder is
`CLAUDE_CONFIG_DIR` for Claude Code and `CODEX_HOME` for Codex. Without it, the hook looks where the harness would by
default.

Each fact's payload has `at`, when the record says it happened:

| Fact | From Claude Code's record | From Codex's rollout |
|---|---|---|
| `message_queued` | a `queue-operation` enqueue, except for its own notes | none |
| `message_sent` | a remove of `absorbed_mid_turn` (how: `mid_turn`); a dequeue (how: `next`, with `joins` when the message was held); a `human` user line between turns (how: `prompt`) | none |
| `message_withdrawn` | any other remove; `popAll` (Up, which puts every queued message back in the prompt to edit) | none |
| `asked` | none: its questions come with the reply (see the next section) | `request_user_input` and `request_user_input_async`; a completed Plan-mode turn's plan, keyed `plan:<turn>` |
| `ask_settled` | an asking call's result: `dismissed` when the interrupt note follows it, else `answered`, with the result's words | the call's output (`aborted by user` means dismissed); async replies, once every question has one; the turn's end; for a plan, the next turn's start and what it opened with |
| `turn_stopped` | `isApiErrorMessage` (how: `error`, with its status); the interrupt note (how: `interrupted`) | `task_complete` (`over`, or `error`); `turn_aborted` (`interrupted`) |
| `task_started` | none: its starts come with tool results (see the next section) | a subagent started; a command left running |
| `task_ended` | a `<task-notification>` that ends a task, the moment it is written | a subagent's end (with its `report`); a command's end |

The data each fact carries:

| Fact | Data |
|---|---|
| `message_queued` | `queued` (its key), `text` (as the harness keeps it), `words` (as the user typed it), `joins_after` (sent after this time, it joins the turn it was written in) |
| `message_sent` | `queued` (the key of the `message_queued` it was; `None` when sent at once, between turns), `text`, `words`, `how` (`"mid_turn"`, `"next"` or `"prompt"`), `joins`, `written` |
| `message_withdrawn` | `queued`: taken back before it was sent |
| `asked` | `call` (its tool call's id, or `"plan:<turn>"`), `kind` (`"question"` or `"plan"`), `questions` or `plan`, `async` (the turn goes on while it asks), `turn`. A harness's own hook can also report a permission it asks before a tool runs (`hooked`): kind `"permission"`, with `call`, `tool`, `said`, `input`, `view` and `agent` |
| `ask_settled` | `call`, `how` (`"answered"` or `"dismissed"`), `result` (what the harness recorded as its answer) |
| `turn_stopped` | `how` (`"over"`, `"interrupted"` for Esc, or `"error"` when it gave up on a model call), `error`, `status`, `turn` |
| `task_started` | `task`, `kind` (`"agent"`, `"command"`, `"monitor"`, `"workflow"`), `label`, `output`, `how` (`"started"`, `"resumed"`) |
| `task_ended` | `task`, `kind`, `status` (`"completed"`, `"failed"`, `"killed"`, `"stopped"`), `report` (what an agent answered, once known) |
| `task_activity` | `task`, `event` (a monitor's event, or an agent waiting on its own background work; `None` when its output grew) |
| `name` | `text`, `by`: the harness's own name for the session |

A notification appears twice in Claude Code's record, first queued and then sent as the user's, so it is recorded as
two `task_ended` events, which read as one.

A `turn_stopped` counts only while no model call began after it.

### Facts derived from calls and answers

Some facts are in what the harness sends and receives rather than in its record. `Harness.derived` reads them, and
the hook's `derive` records them beside the session's reads, each keyed by the harness's own ids (`<type>:<key>`):

| Type | Key | When |
|---|---|---|
| `asked` | the asking call's id | an answer ends with a call that asks the user (Claude Code's AskUserQuestion, ExitPlanMode); a plan's text is read from the plan file the session wrote |
| `ask_settled` | the asking call's id | a call carries the asking call's result: `dismissed` when it is an error and the interrupt note comes with it (Esc rejects the call), else `answered` |
| `task_started` | `<task>.<call>` | a tool's result says a background task started or resumed, labeled by its call |
| `task_ended` | `<task>.<call>`, or `<task>.<crc of the notice>` | a task was stopped (TaskStop); a notice says it ended; an agent's report was handed back |
| `task_activity` | `<task>.<crc of the notice>` | a monitor's event; an agent waiting on its own background work |

A plan sent back with changes requested is an error too, but with no interrupt note, and its turn goes on. The
session-file watcher also records `ask_settled`. The hook's comes sooner once a call goes out, and the watcher's covers
Esc, which makes no call.

An answer's facts are read once it is complete. A call's facts are read from its last answer on (the results and
notices after it), except the questions, which that answer already recorded. Codex's questions and tasks come from its
rollout instead (`asks_recorded`).

While it follows a record, the watcher also checks each running background task's output file every 5 s and records
`task_activity` when the file grows, so nothing else has to read a file to know a task is alive.

Galaxia's file activity app records what each tool call did to files as `file_touched` events, keyed
`<call>:<how>:<path>`, with the property `call_id`. It reads each call and result through its harness's rules (the
view and `Action` that `read` gives), not by tool names and input keys.

### Events Galaxia writes itself

A few events record what was sent or typed to an agent through Galaxia:

| Type | Payload | What it is |
|---|---|---|
| `chat_sent` | `text` | a message sent from Chat; while the agent is at work, the runtime's queue holds it until the turn ends |
| `answer_given` | `call`, `summary`, `expect` | an answer given through Galaxia to what the agent asks, and whether the harness recorded it, kept across a restart |
| `terminal_input` | | keys typed into the agent's terminal, one event per burst (2 s quiet): enough to check that nothing was typed since a question was asked |
| `actor_message` | `kind`, `to`, `to_name`, `text` | a message one agent sent another (`galaxia actors send`, or `new` for a new agent started with it) |

The full catalog of event types, with what each holds, is `galaxia/agents/model/event_types.py`.

Readers leave records out of every view of the conversation. They take the user's words, as typed, from the `words`
and `kind` properties, or else from `Harness.words`, so nothing outside the harness folder parses a harness's
wrappers.

## The hooks

`ProxyHook` (`galaxia/agents/execution/model_calls/hook.py`, with `turn.py`) holds what every proxy hook does. It
records:

- every call it sees (`model_call`);
- a reply's parts as they stream, and its end (`reply_part`, `reply_end`);
- a failed call (`call_failed`);
- a side call's recap or title, read by the subclass (`side_answered`);
- the facts derived from calls and answers (`derive`).

From a session's first call on, it also follows the session's record (`following`, the watcher above).

The harness's own hooks report to the hook server too, at `/ag/hooked` under the URL's `/h/<group>/`. A permission
the harness asks in its terminal before a tool runs (`hooked`) is recorded as `asked`. The hook server answers the
harness's hook with `{}` at once, deciding nothing, so the harness shows its dialog as usual.

Each subclass keeps its own flow: for Claude Code, its id continuity, claims, counting, suggestions and compaction;
for Codex, its runs, side calls and compaction. A subclass gives `harness` (the harness's rules), `ANSWERED` (its key
in the hook server's `request.state`) and `answer_items`, and may override `overtaken` and `side_answered`.

On a hang-up (499), the Claude Code hook also withdraws what the call stored, but only while Claude Code is still
running (an Esc). Once its process has ended, for example because its terminal was closed, the message is kept.

## Antigravity

Galaxia's support for Antigravity's CLI, `agy`, is in `galaxia/agents/execution/harnesses/agy/` and was written
against agy 1.4.12. ag hooks agy's Gemini API route (`modelProvider: "gemini"`, `GEMINI_API_KEY`,
`GOOGLE_GEMINI_BASE_URL`), not the Cloud Code API it calls when signed in with Google. Its calls are the public Gemini
API's (`streamGenerateContent?alt=sse`), which the hook server's trace reads (`gemini_response`).

agy's headers name neither the session nor what a call is for. Its system instruction's `<user_information>` names
the conversation and the working directory. Its title call (`TITLE_PROMPT`, made before the first turn's call) is
matched to its conversation by the run (`/r/<pid>`) once its answer is back. Each part of its contents is one item
and one event, as agy sends them back.

What Galaxia supports:

- **The hook and launch.** Events in, context back, `model_call`, `reply_part`, `reply_end`, `call_failed`, the title
  as `name`, the launcher, `command`, and starting in a terminal. Like Codex, agy picks its conversation's id at its
  first call (`picks_session_id`). Its first message is passed as `--prompt-interactive=` (`first_prompt`).
- **Subagents.** A call whose system instruction holds a `<subagent_reminder>` naming its caller is a `SUBAGENT` call
  in the caller's session. It passes through unchanged and is recorded on the caller's channel, like Claude Code's.
  The subagent is a background task of its caller. `invoke_subagent`'s result starts it, with its conversation id, and
  its transcript as the output followed. It is active while it sends messages to the caller (`AGENT_REPORT`), ends once
  its own answer calls no tool, and resumes when called again.
- **Compaction.** A call whose last content is the continuation-summary prompt (`COMPACTION_PROMPT`) is a
  `COMPACTION` call. As for Codex, the hook builds the answer itself: ag's context, read-only, with agy's prompt last.
  The `<CONTEXT_SUMMARY>` its next calls open with is `COMPACTION_SUMMARY` and isn't stored. agy compacts by itself
  once its count reaches 256,000 tokens, whatever the model's window, and this can't be turned off. So the launch puts
  that limit in the hook's URL for ag to stay under.
- **Questions.** `ask_question` gives `asked` from the answer, and `ask_settled` from its result (`A<n>: ...`, or
  `User Skipped` on Esc). agy continues either way. Its dialog can be answered from the page (`answer_keys`: arrows,
  Space to pick several, "→" to the next question, Enter, and "Write-in..." after the options). Its `box` is a ">" row
  between two rules, with the cursor hidden while a dialog (a question, a permission, its folder trust) has the keys.
- **Background commands.** `run_command`'s "Tool is running as a background task with task id" starts one, and the
  `SYSTEM_MESSAGE` `Task id "..." finished with result` (`TASK_NOTICE`) ends it.
- **Its record.** agy keeps `conversations/<id>.db`, a SQLite database with a row per step. A row's status changes in
  place, and its payload is protobuf. Its `Follower` reads the database directly. An `ERROR_MESSAGE` step is a
  `turn_stopped` with how `"error"`, its text and HTTP status. The name in `annotations/<id>.pbtxt` is a `name`. Esc
  marks the current step `CANCELED`, which ends the turn. Messages queued during a turn aren't in the record, but agy
  sends a stopped turn's message again with the next one, so nothing is taken back.
- **Renaming, models and instructions.** It is renamed with `/rename <name>` and through its annotations file. Its
  models are listed with `agy models`, using the key its config entry sets. agy has no option for added instructions,
  so its launch removes `--append-system-prompt` from the arguments, and its hook adds the text after the system
  instruction of each of the run's calls.

Not supported yet:

- agy's headless mode (`agy -p --output-format stream-json`).
- Showing its permission prompt as waiting. Galaxia shows the agent as running while agy asks to run a command.
- Recorded fixtures for its versions.

## Adding a harness

A new harness needs no change anywhere else in Galaxia: not in the platform, and not in shared modules such as
`shell.py` or the hook base. You add its folder, with its class, and its line in `HARNESSES`. Everything the rest of
Galaxia needs to know about a harness is a field or method that every harness has, read through its class.

### Built in, or your own

A built-in harness is a folder in `galaxia/agents/execution/harnesses/`, with its class in `__init__.py` and a line in
`HARNESSES`, in the package's `__init__.py`:

```python
HARNESSES: Dict[str, Harness] = {h.name: h for h in (Claude(), Codex(), Agy(), Pi(), Opencode())}
```

A harness of your own needs no change to Galaxia. Name its class in a section of the home's `config.toml`:

```toml
[harnesses.toy]
class = "toy_harness.py:Toy"       # "file.py:Class" relative to the home, or "module:Class"
command = ["/usr/local/bin/toy"]
```

You can also split the name into `file = "toy_harness.py"` and `class = "Toy"`. The class must subclass `Harness`.
Keep your own harnesses and policies in the home's `plugins/` folder, and name them in the settings by file. Because
the harness is named in the settings, every process that reads harnesses finds it: the agent service, a hook server,
the context worker and the edit guard. `galaxia config` shows each harness's class, adaptor, command and environment
as they resolve.

A harness's settings are its `[harnesses.<name>]` section laid over its class's `defaults`, which are
`{"command": [], "env": {}}` unless the class adds more. `command` must not be empty, and `env` must be a table.
`setting_notes` gives a comment line for each setting, written when the section is first written out.

This toy harness, from Galaxia's own tests, is enough to be listed, started headless and shown. Its messages are
`{say}`, `{ask}`, `{look, id}` (a read), `{run, id}` (a shell command) and `{saw, id}` (a result):

```python
import os
from galaxia.agents.execution.harnesses import Action, Harness, Kind, Part, Shape, ToolCall, ToolResult

class Toy(Harness):
    name, label = "toy", "Toy"
    headless = "turn"
    session_env = ("TOY_SESSION",)
    memory_folder = r"/\.toy/memory/([^/]+)"

    def own_folders(self, env=None):
        return [os.path.join(os.environ["TOY_TMP"], ".toy")]

    def command(self, session, resume=False, model=None, permission_mode=None, fullscreen=True, instructions=None,
                cwd=None):
        return ["--session", session, *(["--resume"] if resume else [])]

    def headless_args(self, session, resume=False, model=None, permission_mode=None, instructions=None, extra=()):
        return ["run", "--session", session, *(["--resume"] if resume else []), "-"]

    def headless_event(self, event):
        return {"ended": True, "error": event.get("why")} if event.get("kind") == "done" else None

    def items(self, history):
        return list(history)

    def read(self, items):
        out = []
        for x in items:
            if "say" in x:
                out.append(Part(Kind.AGENT, "assistant", x["say"]))
            elif "ask" in x:
                out.append(Part(Kind.USER, "user", x["ask"], words=x["ask"]))
            elif "look" in x:
                out.append(Part(Kind.TOOL_CALL, "assistant", tool=ToolCall(x["id"], "look", {"file": x["look"]}, Action.READ,
                                [x["look"]], view={"shape": Shape.READ, "title": "Look", "path": x["look"]})))
            elif "run" in x:
                out.append(Part(Kind.TOOL_CALL, "assistant", tool=ToolCall(x["id"], "run", {"line": x["run"]}, Action.SHELL,
                                view={"shape": Shape.SHELL, "title": "Run", "command": x["run"]})))
            elif "saw" in x:
                out.append(Part(Kind.TOOL_RESULT, "user", x["saw"], result=ToolResult(x["id"], False, x["saw"])))
            else:
                out.append(Part(Kind.OTHER))
        return out
```

The test runs it with the stub in place of a real program, which is why it needs no adaptor. A real launch needs
one: `launch` refuses a class that names none.

### Step by step

1. **Lay out the folder.** Write one module per part, each a subclass of its base (`InfoBase`, `TranscriptBase`, and
   so on), and combine them with `Harness` in `__init__.py`. Write only what differs from the bases.
2. **Say what it is.** In `info.py`, set `name` and `label`, and put its mark in `mark.svg` (below). Then set the
   flags that describe how it behaves (see [What every harness can say](#what-every-harness-can-say)).
3. **Read its calls.** In `transcript.py`, implement `items` and `read`, which are required, and `call`, which
   returns `None` by default (calls unknown). Give each piece its `Kind`, each tool call its `Action`, `paths` and
   `view`, and each result its `task` where it starts or stops one. Add `words` if the harness wraps the user's words,
   and `derived` for what its answers ask and the background tasks its results start.
4. **Follow its record.** In `record.py`, implement `record_path` and `follower` if the harness keeps a record of each
   session, and `rename` if it keeps a name Galaxia can set. Without them, Galaxia doesn't know the facts only the
   record carries: queued messages, questions answered in the terminal, Esc.
5. **Run it.** In `launcher.py`, give its `defaults` and `launch(run, settings, home)`. `launch` starts anything that
   must start first, such as the hook server, and returns the command and environment for one run (a `Launch`). The
   base `launch` raises `LaunchError`, so a harness without one can't be started. For a terminal, implement `command`
   (in the launcher) and the screen-reading members in `terminal.py`. A harness can run in a terminal exactly when its
   class overrides `command`. For headless runs, set `headless` and implement `headless_args` and `headless_event`.
6. **Connect it to ag.** In `calls.py`, name its `adaptor` (Python `"module:Class"`, or TypeScript `"path.ts:Export"`
   relative to the folder that holds `galaxia/`) and, for a proxy harness, the `hook` (`"module:Class"`) its hook
   servers run.
7. **Name its files.** In `files.py`, list its file-editing tools (`edit_tools`) and its own folders
   (`own_folders`).
8. **Register it** in `HARNESSES`, or name it in your home's settings.
9. **Test it** (see [Testing a harness](#testing-a-harness)).

#### The mark

`mark()` returns the harness's mark: a 24x24 SVG of its logo on its color, read from `mark.svg` in the folder of the
module that defines its class (or a class it inherits from). It appears on its agents' avatars and on the controls
that start one.

#### The adaptor

An adaptor is the policy-specific half of a hook. It turns the harness's messages into events and the context back
into messages, and declares which of each it handles. It is a Python subclass of `Adaptor`
(`galaxia/agents/execution/model_calls/adaptor.py`), or a TypeScript class implementing `Adaptor<M>` (`adaptor.ts`)
with the same declarations as static fields (`adaptorName`, `outputs`, `accepts`, `properties`):

```python
from galaxia.agents.execution.model_calls.adaptor import AG, CHANNEL, CWD, Adaptor


class MyAdaptor(Adaptor):
    name = "mine"
    outputs = TYPES                        # the event types to_events emits
    accepts = outputs + (AG,)              # what to_messages can show: event types and ag messages
    properties = (CHANNEL, CWD)            # the properties the hook sets

    def to_events(self, messages):
        return [{"type": kind_of(m), "id": m["id"], "payload": m, "text": text_of(m)} for m in messages]

    def to_messages(self, context, messages):
        return [as_system_message(e["text"]) if e["type"] == AG else e["payload"] for e in context]
```

`TYPES`, `kind_of`, `text_of` and `as_system_message` stand for the harness's own event types and logic.

- `to_events` returns one dict per event: `type` (one of `outputs`), `id`, `payload`, and optionally `text`, `tokens`
  and `properties`.
    - **`id`:** the harness re-sends its whole conversation on every call, so give each message a stable id, such as
      the harness's own id or a hash of the message. Each message is then stored once.
    - **Splitting:** make one event per unit the policy should see. If an assistant message holds both text and tool
      calls, split it, as the Pi adaptor does.
    - **`text`:** what the policy should read, such as the words, a tool call's name and arguments, or a tool's
      output, without ids and metadata.
    - **`tokens`:** set it to 0 for opaque content such as encrypted reasoning.
    - **`properties`:** the event's own values, besides those the hook sets on every event. Declare each in
      `event_properties`.
- `to_messages` gets events in the order the model should see them, and must rebuild valid messages for the
  harness's API. It also shows the policy's `ag` messages, as a developer, system or user message.
- The declarations are checked. ag refuses to run a policy that doesn't accept every type in `outputs` and every
  property in `properties`. An event of an undeclared type makes the hook send the harness's own messages unchanged,
  and a context entry not in `accepts` is noted.

Claude Code's and Codex's adaptors are `HarnessAdaptor`s, built on the harness's rules. The rules read each piece as a
`Part` of a `Kind`, and the adaptor says which event type each kind becomes (`event_types`, with `other` for any kind
not listed). It carries what the rules read as the event's properties (`kind`, `words`, `action`, `call_id`). Pi's and
OpenCode's adaptors are TypeScript.

### What every harness can say

These fields and methods are how the rest of Galaxia knows about a harness without naming it. Each has a default in
the bases, so a harness sets only those where it differs.

How it looks, and how its terminal behaves:

| Member | What it says |
|---|---|
| `label`, `mark()` | its name for people, and its mark |
| `fullscreen` | whether it runs full screen (redrawing its own screen as the page scrolls) or classic (printing into the terminal's scrollback) |
| `screen_env(fullscreen)` | the environment that picks that screen, where its environment chooses it |
| `picks_session_id` | it picks its session's id itself (Codex's thread, agy's conversation): a session it starts uses the starter's id until its first call names its own, and is then renamed to that |
| `esc_takes_back` | when stopped with Esc before any answer came, it puts the user's message back in its message box (Claude Code) |
| `queue_ends_with_process` | the messages it queues live in its process: once that ends, none of them is sent |
| `stopped_says` | how its terminal says a turn stopped short: `lead` (the mark before the words), `interrupted`, `error`, `error_status`, `reasons` |
| `runs_in_terminal` | it can be started in a terminal here: its class overrides `command` |
| `rename(...)`, `rename_command(name)` | how a session is named in its own store, and in its running terminal |

What it asks the user, and when its turn is over:

| Member | What it says |
|---|---|
| `record_ends_turns` | its record ends a turn that no model call Galaxia saw ended (Codex's rollout: a turn's `task_complete`) |
| `asks_shown_again` | a terminal opened after it asked still shows the ask; otherwise the ask is answered with a message, not its dialog's keys |
| `messages_answer_asks` | a message typed into its terminal while it asks would answer the ask: a message then answers its plan, or waits until its question is answered |
| `ask_says` | how a reader answers it: `plan_verb`, `plan_choices` (each a button `{id, label, title, primary}`), `plan_change` (`{label, title}`), `own_answer` |
| `reply_block` | a block its model writes in a reply that its terminal draws apart, `{open, close, title}`: Codex's proposed plan |
| `asks_recorded` | what it asks in its terminal is in its own record, so its answers' asking calls are not read for it again |
| `answer_keys`, `answer_expected`, `answer_summary` | the keys that answer a question or plan, what it then records, and the answer in one line |
| `box(screen)` | where a message typed now would go: `Box.EMPTY` (its empty message box has the keys), `Box.HOLDS` (the box holds something not sent), `Box.AWAY` (a dialog, menu, question or permission has the keys) |
| `menu_shown(screen)`, `pick_keys(shown, place)` | a menu it shows as it starts (an update, a folder to trust, a project's MCP server, a way to sign in), and the keys that pick an option |
| `permission_shown(screen)`, `permission_keys(choice, shown)` | the permission dialog its screen shows, and the keys that answer it |
| `hooked(report, at)` | the facts a report from one of its own hooks says, such as a permission asked |

Running headless, with no terminal:

| Member | What it says |
|---|---|
| `headless` | `"session"`: one process for the session, one message per line on its stdin (Claude Code's stream-json, and Codex through `codex app-server`); `"turn"`: a process per turn, with the message on its stdin, then closed; `None`: no headless mode, run in a terminal |
| `headless_args(...)` | its arguments for a headless run, as `command` takes them |
| `headless_message(text)` | what goes on its stdin for a message (by default the text unchanged) |
| `headless_event(event)` | what one JSON line on its stdout says: `{"ended": True, "error": ...}` for a turn's end, `{"error": ...}` for a turn that failed, `{"session": ...}` for its own id for the session, or `None` |
| `headless_driver(...)` | a driver for a harness driven through its own protocol (`driver.py`); by default one built from `headless_message` and `headless_event` |
| `answer_message(ask, choice)` | the message that answers an ask it holds open while headless (Codex's plan) |

What a run is given, and what is its own:

| Member | What it says |
|---|---|
| `mcp_args(name, url)` | its options that give it an MCP server's tools for one run; `None` when it takes none |
| `unasked_args(server, tools)` | its options that let it call the given tools of an MCP server given by `mcp_args` without asking first, whatever its permission mode (used for the platform's own tools); `[]` where it asks for none, or can't be told |
| `own_subagents_off()` | its options that leave its own subagent tool out of one run, so its agent starts subagents as actors with the platform's tools (`[agents] subagents = "actors"`); `[]` where it has none, or it can't be turned off (Antigravity) |
| `instruction_args(text)` | its options that add text to its instructions for one run |
| `first_prompt(text)` | its arguments that start a session with a first message (by default `["--", text]`) |
| `trust(cwd, env)` | what makes it start in a folder without asking whether to trust it |
| `edit_guard_args(command)`, `guard_path(given)`, `guard_refusal(why)` | the edit guard: a command run before each call of its own file-editing tools, which may refuse the edit (Claude Code's hook) |
| `edit_tools` | its own file-editing tools, each with the input key that names the file it writes |
| `own_folders(env)` | the folders and files it keeps for itself (its records, settings, memory): changes there are not a session's work |
| `memory_folder` | where it keeps its memory of a directory, as a pattern whose one group is the part named after the directory |
| `saves`, `save_files(kind, directory, made)` | where Galaxia can save an AGENTS.md, a skill or memories for it, and the files saving writes |
| `session_env` | the environment variables a session of it sets for what it runs, not passed on to another session |
| `hooked_env` | the variables its launch points at its hook server |
| `environment` | the variables its side of the context manager reads: `(name, default, what it does)` |
| `models(env)` | the models it lists |
| `describe(settings, env)` | what its settings resolve to, for `galaxia config` |

### Testing a harness

Several tests hold the harnesses to this design:

- **`tests/context/test_harness_kit.py`** checks the harness rules' imports (see [The layers](#the-layers)) in every
  module of a harness folder other than `adaptor.py` and `hook.py`.
- **`tests/test_harness_conformance.py`** checks that every harness is a plugin of the contract: its info and its
  parts, each part what the contract says, and present exactly when its info says so. It also replays the recordings
  in each harness's `tests/` folder. Each run goes through the reducer and Chat's view moment by moment and must pass
  Chat's checks, and each menu screen must be read by the harness's terminal part. A new harness, or one of your own,
  gets these checks by being in the registry and having recordings.
- **`tests/context/test_harness_fixtures.py`** checks every harness version's fixtures. Each
  `tests/context/fixtures/harnesses/<harness>/<version>/` folder holds a live session's model calls (one of each kind,
  with headers and trimmed bodies), its longest conversation and the harness's own record. `expected.json` holds what
  the harness's rules read from them: calls, parts and `words`, derived facts as the hook's `derive` gives them, the
  follower's facts and answer keys. A new version gets a new folder, and older ones must still read as they did.
  Fixtures exist for Claude Code 2.1.311 and 2.1.314, and Codex 0.164.0.
    - A failure means a rule now reads one of them differently, which is either a fix or a break. To accept a fix,
      write the reading again with `python tests/context/probe/rewrite.py <folder>`, and review the change before
      committing it.
    - `tests/probe/probe.py <harness>` makes a new folder from a live run. It wraps the harness's command so that a
      tap records each call as sent. It drives the session through every feature with the platform's API, triggers
      the API error by having the tap refuse a message's calls, and reports what it couldn't trigger.
- **`tests/test_harness_untouched.py`** checks that the platform's code names no harness. It reads the Python by
  tokens and the page's script line by line, skipping comments and docstrings, and lists each name left with the
  reason it is no harness's rule. It also names the toy harness above in a home's settings and checks that the
  platform lists it (runnable, available, its looks) and knows its own folders, session variables and memory folder.
  It then starts it headless, with a fake ag, and checks that its messages and calls show in the transcript's parts
  and its commands and files in Chat.

Set `GALAXIA_STUB_HARNESS` to run the stub (`stub/`) in every harness's place, in tests, test homes or a dry run on a
copied home. Nothing real is then started or resumed.

## Known limitations

- A session run outside Galaxia's launcher has no record followed, because the watcher learns a session's record from
  the launcher's URL.
- Pi's and OpenCode's plugins record each call and answer, but none of the facts the Python hooks derive or follow, so
  their questions and background tasks are unknown.
