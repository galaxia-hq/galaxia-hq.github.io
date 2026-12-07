---
title: Documentation
---

## Overview

Galaxia is a platform where AI agents work with you across apps: notes, a browser, Slack, a LaTeX editor, or an app
you build yourself. It enables using AI agents that have persistent knowledge of your actions across all your
interactions in different apps. It uses the [Actor-Gatherer](../posts/actor-gatherer/index.md) framework to manage the
context of the agents, so agents have context about the user's tasks and their overall goals, even from other apps the
user has interacted with. Galaxia runs and manages agents on top of existing coding harnesses, including Claude Code,
Codex, Antigravity, OpenCode and Pi.

<figure class="wide narrow">
  <img src="../posts/galaxia/figures/architecture.png" alt="Galaxia's architecture: the application layer above the agent layer">
  <figcaption>Application and agent layers in Galaxia. See our <a href="../posts/galaxia/#architecture">blog post</a> for more details.</figcaption>
</figure>

Galaxia has two layers. The *application layer* runs the apps that you and your agents share, each with a user
interface and tools for agents; its *platform server* handles routing, access control and concurrency control for every
call. The *agent layer* runs the agents on their harnesses and records events from every app in one log, from which
Actor-Gatherer builds each agent's context. The two layers talk through *AgentAPI*.

Galaxia comes with:

- **[Harnesses](developers/harnesses.md):** use it with Claude Code, Codex, Antigravity, OpenCode and Pi.
- **Apps:** Files, Notes, Browser, LaTeX Editor, DocWriter, Paper news, Slack and Terminal. See
  [The apps](quickstart.md#the-apps).
- **A context management policy:** the [Actor-Gatherer](../posts/actor-gatherer/index.md) framework, which enables
  context sharing across agents, and better context management in long sessions.
- **Extensible platform:** Galaxia is built to be extensible. You can add your own [apps](developers/writing-an-app.md),
  [user interface modifications](developers/ui-extensions.md),
  [interfaces for interacting with agents](developers/the-screens-apps.md#chat), [harnesses](developers/harnesses.md),
  and [context management policies](cli.md#contextpoliciesname).

## Using Galaxia

- [Quick start](quickstart.md): install and start Galaxia, then give your first actor a task.
- [The `galaxia` command](cli.md): the commands and options of the `galaxia` CLI, the home folder, and the settings
  file.

## For developers

- **Writing an app:**
    - [Overview](developers/writing-an-app.md): what an app is, and how to run it.
    - [Standalone apps with Galaxia agents](developers/standalone-apps.md): How to connect an app to Galaxia and interact with its agents.
    - [Apps inside Galaxia](developers/inside-galaxia.md): How to build an app inside Galaxia.
    - [Testing an app](developers/testing-an-app.md): testing an your app.
    - [The app protocol](developers/app-protocol.md): Reference protocol between Galaxia and apps.
- **Apps for agents:** Apps designed only for agents and without a user interface, including [context sources](developers/context-sources.md), which provide information updates to agents, and [executors](developers/executors.md), which run agents' commands and file tools (e.g., bash for agents).
- **System apps:** [Galaxia's own apps](developers/galaxias-own-apps.md), first-party apps with special privilages for interacting with agents and building UI elements.
- **Customizing Galaxia's UI:**
    - [The screen's apps](developers/the-screens-apps.md): apps that build the UI and show interaction with agents: Chat, Sidebar, Launcher, Notifications, 
      Monitor, Groups and Settings.
    - [UI extensions](developers/ui-extensions.md): commands, menu items, badges and status items that any app adds
      to Galaxia's UI.
- **Working on Galaxia:**
    - [Harnesses](developers/harnesses.md): how Galaxia runs a coding agent, and how to add one.
    - [Developing Galaxia](developers/developing-galaxia.md): working on Galaxia itself.
