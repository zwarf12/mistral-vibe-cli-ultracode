# mistral-ultracode

GitHub: <https://github.com/zwarf12/mistral-vibe-cli-ultracode>

The **ultracode** Vibe setup: a ready-to-use `.vibe/` configuration for [Mistral Vibe](https://mistral.ai) that adds an adversarial, multi-subagent coding workflow on top of the standard agent, plus the `AGENTS.md` that makes it discoverable.

## What is ultracode?

`ultracode` is a custom orchestrator agent. For every task it classifies the request (trivial / single / multiple), researches externally and locally, plans, and then delegates the actual work to named subagents — with red-team reviews and verification loops around every change:

```
request → classify → research → plan (approval gate) → implement → red-team ×3 → triage → fix loop → verify
```

Multi-file tasks are split into subtasks that are researched and planned in parallel, implemented strictly sequentially (never two `implement` agents at once, to avoid merge conflicts), and finished with a final integration review over the whole diff.

The workflow is inspired by the **claude ultracode workflow** (the same orchestrator-plus-subagents pattern originally built for Claude Code), ported to Mistral Vibe with the agent configs, hooks and `AGENTS.md` in this repo.

## One setup, two repos

This repo is not standalone — it is the **agent half** of a two-repo setup. The companion repo **[mistral-vibe-cli-dockerized](https://github.com/<github-username>/mistral-vibe-cli-dockerized)** provides `install-mistral.sh`, which runs the Vibe CLI in Docker with one container per project. The two connect directly:

- The installer seeds a shared global `.vibe` (`~/.config/mistral-container/mistral/vibe/`) and each project's `.vibe` symlinks to it — drop this repo's `.vibe/` content there, or symlink a project's `.vibe` to this repo.
- The installer writes a global `AGENTS.md` and mounts it read-only as `~/.vibe/AGENTS.md` in every container — this repo's `AGENTS.md` (with the subagent list) is exactly the file to install there, so ultracode is discovered inside the containers too.
- The installer pins `VIBE_DEFAULT_AGENT=base`, matching `default_agent = "base"` in this repo's `.vibe/config.toml` — which is why the base agent must stay (see below).

## Repository layout

```
├── AGENTS.md                  ← required: declares the subagents so ultracode is used, not ignored
└── .vibe/
    ├── config.toml            ← default_agent = "base", sculta MCP server
    ├── hooks.toml             ← pre_tool guard hook (strict)
    ├── hooks/
    │   └── guard_dangerous.py   deny rm -rf /, mkfs, dd to /dev, DROP TABLE, force-push to protected branches, ...
    └── agents/
        ├── ultracode.toml     ← the orchestrator (adversarial multi-subagent workflow)
        ├── base.toml          ← default agent: standard conduct rules (see below)
        ├── research.toml      ← read-only: deep local + external research
        ├── planner.toml       ← read-only: fixed-format plans (the approval checkpoint)
        ├── implement.toml     ← the only role allowed to edit files
        ├── redteam.toml       ← read-only: adversarial review of diffs
        └── verifier.toml      ← read-only: tries to disprove findings, runs builds/tests
```

## Why AGENTS.md is part of the setup

Vibe has **no tool that lists subagents** — subagents are spawned by name via `agents.spawn({ config_name: ... })`, and the agent only knows the names that are written down somewhere it reads. The `AGENTS.md` in this repo was therefore adjusted: its *Available subagents* section explicitly names `research`, `planner`, `implement`, `redteam`, `verifier` and states that "the `ultracode` agent orchestrates them through the full workflow."

Without that adjustment, a session running under the default agent would not know these names exist and **ultracode would simply be ignored** — the workflow would never trigger. `AGENTS.md` applies to every agent and carries only cross-cutting rules (instruction hierarchy, environment, subagent list), so it is safe to keep at a repo root as a project-level `AGENTS.md`, or to install it as the user-level `~/.vibe/AGENTS.md`.

## Why the base agent is necessary

`config.toml` sets `default_agent = "base"`, and the installer for the dockerized setup pins `VIBE_DEFAULT_AGENT=base` as well. Every session therefore starts as the **base** agent, and `AGENTS.md` is read as the base agent's cross-cutting rules. That is exactly what makes the AGENTS.md adjustment effective: the base agent is the one that reads the subagent list and can hand over to `ultracode`. The base agent is also the sane fallback for everyday work — you switch to `ultracode` only when you want the adversarial pipeline. Removing `base.toml` (or changing the default) would break both the discoverability of ultracode and normal sessions, so **keep `base.toml` in the setup**.

## How to use it in a project

1. Copy (or symlink) this repo's `.vibe/` into the project root, or into the shared global dir so every project's `.vibe` symlinks to it:
   ```bash
   ln -s /path/to/mistral-ultracode/.vibe /path/to/project/.vibe
   ```
2. Place `AGENTS.md` at the project root (project-level) or as `~/.vibe/AGENTS.md` (user-level, mounted read-only in the dockerized setup).
3. Either set `default_agent = "ultracode"` in `.vibe/config.toml`, or keep `base` as default and start ultracode explicitly when needed.

## Files

| File | Purpose |
|---|---|
| `.vibe/agents/ultracode.toml` | Orchestrator: classify → research → plan → implement → review loop; only trivial edits done directly |
| `.vibe/agents/base.toml` | Default agent with the standard conduct rules (authorization, read-before-edit, minimal diffs, prove-it-works) |
| `.vibe/agents/research.toml` | Read-only deep research, local codebase + external sources with URLs |
| `.vibe/agents/planner.toml` | Read-only fixed-format plans; the plan is the approval checkpoint |
| `.vibe/agents/implement.toml` | Sole role permitted to edit files |
| `.vibe/agents/redteam.toml` | Read-only adversarial review (correctness, security, compatibility) |
| `.vibe/agents/verifier.toml` | Read-only: disproves findings, runs builds/tests, PASS/FAIL verdicts |
| `.vibe/hooks.toml` + `.vibe/hooks/guard_dangerous.py` | Strict `pre_tool` hook that denies destructive shell commands before they run |
| `.vibe/config.toml` | `default_agent = "base"` + `sculta` MCP server (3D) |
| `AGENTS.md` | Cross-cutting rules + the subagent list that makes ultracode discoverable |
