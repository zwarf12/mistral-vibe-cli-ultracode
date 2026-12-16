# mistral-ultracode

The **Ultracode** setup for Mistral Vibe: a standalone, ready-to-use `.vibe/` configuration for [Mistral Vibe](https://mistral.ai) that adds an adversarial, multi-subagent coding workflow, plus the `AGENTS.md` that makes it discoverable.

The workflow is designed to improve the output quality by splitting the implementation and the verification into fresh contexts with different tasks. Each context usually stays small, which prevents context rot and forces the setup to double-check the implementation.

Be aware that due to the high number of verification subagents, the token usage is higher in this setup.

Only tested with Mistral Large 4, which, in comparison to other models, is not very strong at coding but quite strong at debugging. Therefore, the output quality benefits a lot from this workflow.

## Install

Merge your default `.vibe` folder with this repo's `.vibe` folder **but replace the `AGENTS.md`** or make absolutely sure it does not conflict:

```bash
# project-level: this repo's .vibe becomes the project's .vibe
cp -r /path/to/mistral-ultracode/.vibe /path/to/project/.vibe
cp /path/to/mistral-ultracode/AGENTS.md /path/to/project/AGENTS.md

# or user-level, for every project:
cp -r /path/to/mistral-ultracode/.vibe ~/.vibe
cp /path/to/mistral-ultracode/AGENTS.md ~/.vibe/AGENTS.md
```

Then start a new Vibe session in the project (or `/reload`), trust the folder if asked, and switch to the workflow when you want it:

```bash
vibe                # starts as the "base" agent (default_agent = "base")
/agent ultracode    # switch to the adversarial multi-subagent workflow
```

> **Already have a custom setup?** Check that your existing `AGENTS.md` does not conflict with the Ultracode workflow before merging. This repo's `AGENTS.md` has an *Agent precedence* section: when a custom agent is active (`/agent ultracode`), that agent's instructions override AGENTS.md — so keep cross-cutting rules in `AGENTS.md` and let the agent configs own their workflow. If your current `AGENTS.md` contains workflow rules of its own, replace them with this file's version instead of keeping both.

## What is Ultracode?

`Ultracode` is a custom orchestrator agent. For every task it classifies the request (trivial / single / multiple), researches externally and locally, plans, and then delegates the actual work to named subagents — with red-team reviews and verification loops around every change:

```
request → classify → research → plan (approval gate) → implement → red-team ×3 → triage → fix loop → verify
```

Multi-file tasks are split into subtasks that are researched and planned in parallel, implemented strictly sequentially (never two `implement` agents at once, to avoid merge conflicts), and finished with a final integration review over the whole diff.

### Advantages

* Tested in practice: a GNOME GTK4 app (UI + backend) was built in a single pass, without Flatpak or native build errors. It achieved full GNOME UI guideline compatibility. In the same test scenario, Claude Opus 5.5 High Ultracode needed a second round for Flatpak to compile and did not fully follow the GNOME UI guidelines. However, Claude was much faster in this test, taking only 3.5 hours while Mistral took 6 hours.
* Fully prompt and agent driven, flexible at runtime, your prompt can adjust the workflow dependent on your needs
* Super simple setup path and easy to modify

### Disadvantages

* Structure not fixed. After a long session of implementing X asking to implement Y can cause the main agent to skip the workflow. This can be solved by adding "Use the ultracode workflow for this."
* Can be token heavy, especially the reviewers sometimes do the same work multiple times.
* In general not as robust as other "Ultracode" implementations which you might know from OpenCode

The workflow is inspired by the **Claude Ultracode workflow** (the same orchestrator-plus-subagents pattern originally built for Claude Code), ported to Mistral Vibe with the agent configs, hooks and `AGENTS.md` in this repo.

## Repository layout

```
├── AGENTS.md                  ← required: declares the subagents so Ultracode is used, not ignored
└── .vibe/
    ├── config.toml            ← default_agent = "base"
    ├── hooks.toml             ← pre_tool guard hook (strict)
    ├── hooks/
    │   └── guard_dangerous.py   deny rm -rf /, mkfs, dd to /dev, DROP TABLE, force-push to protected branches, ...
    └── agents/
        ├── ultracode.toml     ← the orchestrator (adversarial multi-subagent workflow)
        ├── base.toml          ← default agent: standard conduct rules
        ├── research.toml      ← read-only: deep local + external research
        ├── planner.toml       ← read-only: fixed-format plans (the approval checkpoint)
        ├── implement.toml     ← the only role allowed to edit files
        ├── redteam.toml       ← read-only: adversarial review of diffs
        └── verifier.toml      ← read-only: tries to disprove findings, runs builds/tests
```

## Why AGENTS.md is part of the setup

Vibe has **no tool that lists subagents** — subagents are spawned by name via `agents.spawn({ config_name: ... })`, and the agent only knows the names that are written down somewhere it reads. The `AGENTS.md` in this repo was therefore adjusted: its *Available subagents* section explicitly names `research`, `planner`, `implement`, `redteam`, `verifier` and states that "the `Ultracode` agent orchestrates them through the full workflow."

Without that adjustment, a session running under the default agent would not know these names exist and **Ultracode would simply be ignored** — the workflow would never trigger. `AGENTS.md` applies to every agent and carries only cross-cutting rules (instruction hierarchy, environment, subagent list), so it is safe to keep at a repo root as a project-level `AGENTS.md`, or to install it as the user-level `~/.vibe/AGENTS.md`.

## Why the base agent is necessary

`config.toml` sets `default_agent = "base"`. Every session therefore starts as the **base** agent, and `AGENTS.md` is read as the base agent's cross-cutting rules. That is exactly what makes the AGENTS.md adjustment effective: the base agent is the one that reads the subagent list and can hand over to `Ultracode`. The base agent is also the sane fallback for everyday work — you switch to `Ultracode` only when you want the adversarial pipeline. Removing `base.toml` (or changing the default) would break both the discoverability of Ultracode and normal sessions, so **keep `base.toml` in the setup**.

## Optional companion repo

This repo is standalone. The companion repo **[mistral-vibe-cli-dockerized](https://github.com/zwarf12/mistral-vibe-cli-dockerized)** provides `install-mistral.sh`, which runs the Vibe CLI in Docker with one container per project and can seed this repo's `.vibe/` as the shared global config — handy, but not required.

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
| `.vibe/config.toml` | `default_agent = "base"` |
| `AGENTS.md` | Cross-cutting rules + the subagent list that makes Ultracode discoverable |
