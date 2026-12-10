---
template: home.html
title: Galaxia
tagline: A Platform for Omniscient Agents
---

Galaxia is a platform that enables both you and your AI agents to interact with different apps (e.g., note-taking, browser, Slack, or an app you build yourself) while providing them with all the relevant information from across apps, including both user and agent interactions, to perform tasks they are given correctly.
Galaxia makes sure the agents always have the right overall context about user actions, tasks, and goals, as it "sees everything", so agents understand user tasks even when those tasks are underspecified or ambiguous. The underlying techniques are described in our blog posts:
[Easing the Burden of Specification with Omniscient Agents](posts/galaxia/index.md) introduces Galaxia, and
[The Actor-Gatherer Framework for AI Agents](posts/actor-gatherer/index.md) presents our context management framework. Galaxia is extensible and works on top of underlying harnesses such as Claude Code, Codex and Antigravity.

<figure class="stack" aria-label="Apps such as Notes, LaTeX Editor, Browser, Slack, Mail, Calendar and others sit on Galaxia, which sits on Actor-Gatherer.">
  <div class="stack-apps">
    <span class="stack-app"><img src="assets/apps/notes.svg" alt="">Notes</span>
    <span class="stack-app"><img src="assets/apps/latex.svg" alt="">LaTeX Editor</span>
    <span class="stack-app"><img src="assets/apps/browser.svg" alt="">Browser</span>
    <span class="stack-app"><img src="assets/apps/slack.svg" alt="">Slack</span>
    <span class="stack-app"><img src="assets/apps/mail.svg" alt="">Mail</span>
    <span class="stack-app"><img src="assets/apps/calendar.svg" alt="">Calendar</span>
    <span class="stack-app stack-yours"><i>…</i>Other apps</span>
  </div>
  <div class="stack-layer stack-galaxia"><img src="assets/logo.svg" alt=""><b>Galaxia</b><span>platform for running agents and applications</span></div>
  <div class="stack-layer stack-ag"><b>Actor-Gatherer</b><span>context management policy</span></div>
</figure>
