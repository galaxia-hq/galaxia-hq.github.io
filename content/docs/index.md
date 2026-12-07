---
title: Documentation
---

## Overview

Galaxia is a platform where AI agents work with you across different apps (notes, a browser, Slack, a LaTeX
editor, or an app you build yourself), and know what you and your other agents have done in each of them. Galaxia
separates **apps** from **agents**: agents are persistent users of the apps, like you, and every agent and app
shares one context. Each agent Galaxia runs is called an **actor**, and runs on an existing coding agent, its
**harness**: Claude Code, Codex, Antigravity, OpenCode or Pi. Actors in the same **group** share context, whichever
harness runs them. Context is managed with [Actor-Gatherer](../posts/actor-gatherer/index.md).

<figure class="wide" style="max-width:420px;margin-left:auto;margin-right:auto"><img src="../posts/galaxia/figures/architecture.png" alt="Galaxia's architecture. The user reaches the application layer's user interface (Chat, Galaxia manager, Notes, Browser, Slack), which talks to the platform server, which talks to the app backends. Below, the agent layer has AgentAPI on top, then execution and coordination (Claude Code, Codex and Gemini agents), then context management and storage (Actor-Gatherer)."><figcaption>The application layer runs the user interface, the platform server and the apps' backends. The agent layer runs the agents and manages their context with Actor-Gatherer.</figcaption></figure>

Galaxia has two layers:

- **The application layer** runs the apps that you and your agents share. Each app has a user interface, which
  Galaxia shows beside the others, and an agent interface, the tools agents use. The **platform server** handles
  every call between the user interface, the apps and the agents: it routes them, checks access (which agents may
  use which apps), and controls concurrency (keeping an agent from editing a file you are editing). It also runs
  each app's backend.
- **The agent layer** runs the agents. Every call between the two layers goes through **AgentAPI**. **Execution and
  coordination** runs agents on their harnesses and passes messages between them. **Context management and
  storage** records events from every app in one log, and manages context with Actor-Gatherer.

Galaxia currently ships:

- **Harnesses:** Claude Code, Codex, Antigravity, OpenCode and Pi, each a class in
  [`galaxia/agents/execution/harnesses/`](https://github.com/galaxia-hq/Galaxia/tree/main/galaxia/agents/execution/harnesses)
  that says how Galaxia starts it and reads its messages.
- **Apps:** Files, Notes, Browser, LaTeX Editor, DocWriter, Paper news, Slack and Terminal (see
  [The apps](quickstart.md#the-apps)), each a repository of its own under
  [github.com/galaxia-hq](https://github.com/galaxia-hq), installed by Galaxia's first start. Chat, the list of
  actors, the new tab's page and Settings are Galaxia's own. You can write apps of your own and install them the same
  way, or use Galaxia's agents from an app you run outside it (see
  [Writing an app](developers/writing-an-app.md), and the example
  [Messenger](https://github.com/galaxia-hq/Galaxia/tree/main/examples/messenger)).
- **Context policy:** `proactive_context_manager`, Actor-Gatherer's policy.

Galaxia is extensible: you can write apps, add harnesses and write your own context policies. See
[For developers](#for-developers).

## Using Galaxia

- [Quick start](quickstart.md): install Galaxia, set the Gatherer's model, start Galaxia, and give your first actor
  a task.
- [The `galaxia` command](cli.md): its options and commands, the home folder, and the settings file.

## For developers

- **Writing an app:**
    - [Outside Galaxia](developers/writing-an-app.md): an app as a program you run, which connects to Galaxia: setting
      it up, how it works with agents, and everything an app specifies.
    - [Inside Galaxia](developers/inside-galaxia.md): the backend, what changes when the app is installed in Galaxia,
      which runs its program; and the panel, the app's page in Galaxia's page, beside the agents' conversations.
    - [Testing an app](developers/testing-an-app.md): an app's tests against an installed Galaxia, in Python and in a
      browser.
    - [The app protocol](developers/app-protocol.md): the contract between Galaxia and its apps, for reference.
- **Apps for agents:** [context sources](developers/context-sources.md), which add to agents' context before each
  model call, and [executors](developers/executors.md), which run agents' commands and file tools.
- **System apps:** [Galaxia's own apps](developers/galaxias-own-apps.md), which draw Galaxia's screen and use the
  system tier.
- **Customizing Galaxia's UI:**
    - [The screen's apps](developers/the-screens-apps.md): the Sidebar, Chat, the Launcher, Notifications, the
      Monitor, Groups and Settings, the places they draw in, and how to change one.
    - [Contributions](developers/contributions.md): an app's commands, menu items, badges and status items on the
      screen's apps and the top bar.
- **Working on Galaxia:**
    - [Harnesses](developers/harnesses.md): how Galaxia runs a coding agent, and how to add one.
    - [Developing Galaxia](developers/developing-galaxia.md): working on Galaxia itself.
