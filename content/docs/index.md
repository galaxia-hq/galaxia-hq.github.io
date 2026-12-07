---
title: Documentation
---

## Overview

Galaxia is a platform where AI agents work with you across apps: notes, a browser, Slack, a LaTeX editor, or an app
you build yourself. Agents use the apps the way you do, and each one knows what you and the other agents have done in
them.

Each agent Galaxia runs is called an **actor**. An actor runs on a coding agent you already have, its **harness**:
Claude Code, Codex, Antigravity, OpenCode or Pi. Actors in the same **group** share context, whatever harness runs
them. Galaxia manages that context with [Actor-Gatherer](../posts/actor-gatherer/index.md).

<figure class="wide" style="max-width:420px;margin-left:auto;margin-right:auto"><img src="../posts/galaxia/figures/architecture.png" alt="Galaxia's architecture. The user reaches the application layer's user interface (Chat, Galaxia manager, Notes, Browser, Slack), which talks to the platform server, which talks to the app backends. Below, the agent layer has AgentAPI on top, then execution and coordination (Claude Code, Codex and Gemini agents), then context management and storage (Actor-Gatherer)."><figcaption>Galaxia's two layers.</figcaption></figure>

Galaxia has two layers:

- **The application layer** runs the apps. Each app has a user interface, shown beside the others, and tools for
  agents. The **platform server** handles every call between the interface, the apps and the agents. It checks which
  agents may use which apps, keeps an agent from editing a file while you edit it, and runs each app's backend.
- **The agent layer** runs the agents, and the application layer reaches it through **AgentAPI**. It starts agents on
  their harnesses, passes messages between them, records what happens in every app in one log, and builds each
  agent's context from that log with Actor-Gatherer.

Galaxia comes with:

- **Harnesses** for Claude Code, Codex, Antigravity, OpenCode and Pi.
- **Apps:** Files, Notes, Browser, LaTeX Editor, DocWriter, Paper news, Slack and Terminal, installed the first time
  Galaxia starts. See [The apps](quickstart.md#the-apps).
- **A context policy**, Actor-Gatherer's `proactive_context_manager`.

You can add to all three: write apps, either installed in Galaxia or running on their own (such as the
[Messenger](https://github.com/galaxia-hq/Galaxia/tree/main/examples/messenger) example), add harnesses, and write
context policies.

## Using Galaxia

- [Quick start](quickstart.md): install and start Galaxia, then give your first actor a task.
- [The `galaxia` command](cli.md): every command and option, the home folder, and the settings file.

## For developers

- **Writing an app:**
    - [Overview](developers/writing-an-app.md): what an app is, and the two ways it can run.
    - [Standalone apps with Galaxia agents](developers/standalone-apps.md): the main guide. An app as a program you
      run that connects to Galaxia, how it works with agents, and every manifest key.
    - [Apps inside Galaxia](developers/inside-galaxia.md): what changes when Galaxia installs and runs your app, and the
      panel it shows in Galaxia's page.
    - [Testing an app](developers/testing-an-app.md): testing an app with Python and in a browser.
    - [The app protocol](developers/app-protocol.md): the protocol between Galaxia and its apps, for reference.
- **Apps for agents:** [context sources](developers/context-sources.md), which add to an agent's context before each
  model call, and [executors](developers/executors.md), which run agents' commands and file tools.
- **System apps:** [Galaxia's own apps](developers/galaxias-own-apps.md), which draw Galaxia's screen.
- **Customizing Galaxia's UI:**
    - [The screen's apps](developers/the-screens-apps.md): the Sidebar, Chat, the Launcher, Notifications, the
      Monitor, Groups and Settings, and how to change one.
    - [UI extensions](developers/ui-extensions.md): commands, menu items, badges and status items that any app adds
      to Galaxia's UI.
- **Working on Galaxia:**
    - [Harnesses](developers/harnesses.md): how Galaxia runs a coding agent, and how to add one.
    - [Developing Galaxia](developers/developing-galaxia.md): working on Galaxia itself.
