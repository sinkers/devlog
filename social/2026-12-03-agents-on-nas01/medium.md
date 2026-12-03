---
title: "Nine agent sessions in tmux on one old server, iOS builds on a Mac mini"
subtitle: "Claude Code sessions in named tmux sessions on a 78 GiB Xeon, a Mac mini build host agents can only reach through eight verbs, and one shared memory bank"
tags: [Claude Code, tmux, Home Lab, iOS Development, AI Agents]
canonical: https://sinkers.github.io/devlog/2026/12/03/agents-on-nas01/
hero: ../../images/2026-12-03-agents-on-nas01/hero.png
hero_alt: "Diagram of the setup on one Tailscale network: the MacBook and the Mac mini attach to nine named tmux sessions on nas01, which also runs Hindsight and k3s with CI runners; nas01 sends builds to the Mac mini through the eight-verb mac command, and drives the printer Pi, which runs OctoPrint, a camera and a USB server for serial boards and other devices"
---

Coding agents mostly wait: on a model, on a test run, on me. What they need
is memory and a process that doesn't die when the laptop lid closes. I moved
all nine of my Claude Code sessions onto an old 16-thread Xeon with 78 GiB of
RAM, one named tmux session per project, and gave iOS builds to a Mac mini
that agents can only reach through a fixed list of eight commands.

The full write-up covers the 30-line script that starts and reattaches each
session, how a reboot brings them back, the Mac mini's forced-command build
host, the printer Pi and its USB server, the shared Hindsight memory bank, and
the limits.
