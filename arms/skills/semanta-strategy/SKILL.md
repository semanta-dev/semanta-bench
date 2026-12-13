---
name: semanta-strategy
description: "Create and maintain STRATEGY.md — the durable anchor for the project (problem, approach, users, success metrics, active tracks, non-goals) — grounded in your org's Semanta knowledge graph. Use when setting direction, before a big brainstorm, when priorities shift, or when the project lacks a written strategy. semanta-workflow's bootstrap and brainstorm read STRATEGY.md as grounding."
---

# Semanta Strategy

The upstream anchor for everything else. `STRATEGY.md` captures *why* the project exists and *what
success looks like*, so downstream brainstorming and planning read it as grounding instead of
re-deriving direction every session. This is the read-once-per-direction-change companion to the
per-feature `semanta-workflow` loop. Tools are written here by their bare name (e.g.
`get_session_context`); depending on how Semanta is installed, your MCP client namespaces them
`mcp__semanta__get_session_context` (direct MCP server) or
`mcp__plugin_semanta_semanta__get_session_context` (the Claude plugin) — match by the trailing name.
They operate within your active organization (memory is org / project / user scoped — see
`semanta-memory`). Under CodeAF neither prefix exists, because CodeAF takes no user-supplied MCP
server; the CodeAF section below uses the `semanta` CLI instead.

**Core principle:** decide direction once, in writing, so every later unit of work inherits it. A
sharp strategy makes brainstorms sharper and plans smaller.

## When to use

- "Set the strategy" / "what are we actually building" / "define direction"
- Before a large brainstorm or a new initiative
- When priorities shift, a track completes, or metrics change
- When `STRATEGY.md` does not exist yet (scaffold it)
- When priorities have clearly drifted from the written strategy and it needs a refresh

## Process

### Step 1 — Load context

Pull the org/project context first: `get_session_context` with your goal (e.g. "set
project strategy") and this project's `project_id`. That returns the relevant memories, prior session
ledgers, and code context so you propose direction grounded in what the graph already knows — not from
a blank page. (Use the same `project_id` throughout — Steps 1, 2, and 5 — so scope-filtered recall
surfaces the strategy facts you persist.)

### Step 2 — Read the existing anchor

Check for `STRATEGY.md` at the repo root.

- **If it exists:** read it fully and treat it as the source of truth. Propose *targeted edits*, not
  a rewrite — preserve sections the user did not ask to change.
- **If it does not exist:** scaffold it from the template in Step 4.

Also `recall(query="project strategy goals target users metrics", project_id="<this
project's id>")` to surface strategic facts already stored in the graph that belong in the doc.
`project_id` selects which memories recall searches: with it, this project's memories plus
org-globals; without it, your own project-less memories plus org-globals. The two sets share
only the org-globals, so search the other before concluding something was never recorded. If the ID cannot be
resolved, omit it rather than inventing one; an invented id returns org-globals only.

### Step 3 — Interview, one question at a time

Fill (or update) each section by asking the user one question at a time, skipping anything the graph
or existing doc already answers. Cite the graph when you can ("recall says the primary users are AI
coding agents — still true?"). Cover:

- **Problem** — what pain does this solve, for whom, and why now?
- **Approach** — the core bet / how this wins vs. alternatives. One paragraph.
- **Users** — primary and secondary personas.
- **Success metrics** — measurable signals (benchmark/retrieval quality, adoption, latency, drift).
- **Active tracks** — the 2–4 workstreams in flight, each a one-line goal + status.
- **Non-goals** — what this deliberately will *not* do (prevents scope creep).

### Step 4 — STRATEGY.md template

Write or update `STRATEGY.md` at the repo root with this structure. Keep it short — one screen is the
target. Date it for change tracking (and semanta-pulse trend reports).

```markdown
# Strategy

_Last updated: <YYYY-MM-DD>_

## Problem
<1–2 sentences: the pain, for whom, why now.>

## Approach
<The core bet. How this wins. One paragraph.>

## Users
- **Primary:** <persona — needs, context>
- **Secondary:** <persona>

## Success Metrics
- <metric — current value → target>
- <metric — current value → target>

## Active Tracks
- **<track name>** — <one-line goal> _(status: on track / blocked / exploring)_
- **<track name>** — <one-line goal> _(status: ...)_

## Non-Goals
- <thing we deliberately will not do>
```

### Step 5 — Persist the anchor to the knowledge graph

After writing `STRATEGY.md`, record that it exists and what it says so future sessions load it
automatically:

```
remember(
  content="STRATEGY.md (repo root) is the project anchor — read it at session start. Current focus: <one-line summary of active tracks>",
  category="fact",
  priority=0.8,
  project_id="<project id if known>"
)
```

If any metric targets or non-goals are decisions that constrain future work, also store them as
`category="learning"` memories so brainstorm/plan surface them later.

### Step 6 — Close the loop

Tell the user which sections changed and remind them the next brainstorm validates ideas against this
strategy. If a drift/health report recommended the change, note it's been addressed.

## Relationship to the workflow

- **semanta-workflow bootstrap** reads `STRATEGY.md` (and `get_session_context`) into the session's
  grounding before any work.
- **Brainstorm** validates each proposed idea against the strategy before presenting approaches.
- **Drift/health signal** — `semanta-pulse` reads knowledge-graph health back here, so drift or stalled tracks can prompt a strategy update.

## CodeAF

CodeAF reads this skill from `.codeaf/skills/`, and it has no Semanta MCP server: it takes no
user-supplied MCP server, so `recall`, `remember` and `get_session_context` are not on its belt. The
`semanta` CLI stands in:

- **Load context (Step 1).** `semanta handoff context --goal "set project strategy"` prints the
  memories, ledgers and code chunks the hosted graph holds, which is the material
  `get_session_context` returns. `semanta handoff read` prints the latest handoff. Pass the same
  `--project <id>` to both, or let it resolve from `SEMANTA_PROJECT_ID` and `.semanta/config.json`.
- **Read strategic facts (Step 2).** `recall` is not on the belt, so read them through that same
  CLI and keep the doc as the source of truth. If no id resolves, omit `--project` rather than
  inventing one: an invented id returns the no-project scope.
- **Persist the anchor (Step 5).** `STRATEGY.md` is still the anchor. Carry its one-line summary
  into the org's memory with `semanta handoff write --notes "STRATEGY.md (repo root) is the project
  anchor; current focus: <active tracks>" --project <id>`, and keep the same line for this machine
  and this folder with CodeAF's own `/remember`, which is not the organization's memory (see
  `semanta-memory`).
- **CodeAF reads `AGENTS.md` and `CLAUDE.md`** at the project root, so the doc's home is unchanged.

## Graceful degradation

If the Semanta MCP server is unavailable, skip the `recall`/`remember`/`get_session_context` calls,
read `CLAUDE.md` / `AGENTS.md` for context manually, and still produce or update `STRATEGY.md`. The
doc is useful on its own; the graph integration is an enhancement. Under CodeAF the server is
never reachable this way, so this is the normal path; the CodeAF section above gives the CLI that
still reads the graph.
