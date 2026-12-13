---
name: semanta-workflow
description: "Knowledge-driven development lifecycle on top of the hosted Semanta MCP: which context to load at which phase (bootstrap, brainstorm, plan, execute, test, debug, review, closeout) and what to persist after. Use when starting multi-step implementation work whose shape is not yet known, or to find the right Semanta hook for a question that came up mid-task. Skip the bootstrap step when the task already hands you the file paths. Also use when asked how Semanta is installed or set up: what `semanta install`, the Claude plugin, and `semanta skills install` each put on the machine, where the skills end up, and what `semanta ingest` uploads."
---

# Semanta Development Workflow

A self-contained, knowledge-driven development lifecycle for any project backed by
your organization's **Semanta** knowledge graph (hosted GraphRAG). Each phase has
explicit hooks: **read** context before acting, **persist** learnings after. In CodeAF
those hooks are the shell command and the turn's own report (see *CodeAF* below).

All tools operate within your active organization and the projects you can access. Tools are
written here by their bare name (e.g. `get_session_context`); your MCP client may prefix them
(`mcp__semanta__get_session_context`, or `mcp__plugin_semanta_semanta__get_session_context` for the
Claude plugin). Match by the trailing name. A tool missing from your tool list is hidden, not gone:
call it through `semanta_call {"name": "<tool>", "arguments": {...}}`. CodeAF is the
exception: it has no user-supplied MCP server registration, so these tools are not on its belt
at all. Run the `semanta` CLI from the shell there (see *CodeAF* below).

## Route before you call

Before any code-intelligence hook below, apply the one-second rule from `semanta-explore`:
**do I already know the exact string to search for, and is the code in this checkout?** If yes,
grep; do not call Semanta. Three shapes justify Semanta calls: unknown vocabulary, another repo
without a checkout, and decision history. Absence questions require grep across every relevant
checkout. See `semanta-explore` for the routing table and `semanta-debug` for the bug-hunt order.

## When to use

Before significant implementation work and, more importantly, **at the moment a question arises
mid-task**, not only at session start.

Each phase lists what is available when its question arises. None of them is a step to run on
every task.

| Phase | When | Hooks |
|-------|------|-------|
| 0. Bootstrap | Goal named, files unknown | `get_session_context` |
| 1. Brainstorm | New feature or idea | `find_similar`, `recall` |
| 2. Plan | Approved direction | `get_entity_graph`, `resolve_dependencies`, persist via `remember` |
| 3. Execute | Per task | `recall` (scoped), `get_definition`, `get_references` for callers outside this checkout |
| 4. Test | Per change | see `semanta-tdd` |
| 5. Debug | On failure | see `semanta-debug` |
| 6. Review | Pre-commit | `recall` prior decisions |
| 7. Closeout | Session end | `remember`, `create_handoff` |

## CodeAF

CodeAF reads a skill where it lives: `<project>/.codeaf/skills` and `~/.codeaf/skills`, plus the
`.agents`, `.claude` and `.codex` folders, each direct child folder holding a `SKILL.md`
(`codeaf manual skills-from-other-tools`). Nothing is copied, and a same-named project skill beats
a home one. CodeAF opens a skill with `use_skill`, or you attach one by hand with `/skill` and
`/skills` (`codeaf manual use-skill`, `codeaf manual putting-a-skill-in-front`).

The seven phases stand. What carries them changes, because CodeAF has no user-supplied MCP server
registration: the hosted Semanta tools are not on its belt. Run `semanta` from the shell for what a
phase needs, and read the repository directly.

- 0. Bootstrap: read `STRATEGY.md` and the files the task names. `semanta` output is what you read.
- 1. Brainstorm, 2. Plan: grep this checkout, and search the wider trees by hand. Put a decision
  worth keeping where the next session reads it.
- 3. Execute: hand each task to a worker with `propose_task`, and read or steer the work with
  `tasks`. The worker gets its own working copy of the repository, and it reports back when it
  lands. The task carries a done-condition, the command that must pass (`codeaf manual tasks`,
  `codeaf manual how-tasks-run`).
- 4. Test: see `semanta-tdd`. 5. Debug: see `semanta-debug`. 6. Review: read the diff and say what
  you did not check.
- 7. Closeout: write the explicit `create_handoff`; no hook writes one for you.

The plugin hooks do not fire in CodeAF: CodeAF has no Claude-Code-style hook events and no
Monitor. What a hook enforced comes back in the turn. CodeAF asks for a short report, the outcome
first, then up to three bullets for changed behaviour, checks and their results, and any remaining
issue, with empty categories left out and failed or unrun checks still stated
(`codeaf manual what-i-can-do`). Your requested length and format override that default.

## 0. Bootstrap (conditional, not a ritual)

**Call `get_session_context` when the task names a goal but no files. Skip it when the task
already hands you the file paths**: context you were given beats context you fetch, and a
bootstrap call whose output you never use teaches you to discount the whole surface.

1. Resolve the `project_id` with `get_project_structure {}` (match `name` or `path`), then call
   `get_session_context` with your goal and that id to pull project memory, recent ledgers, and
   relevant code chunks within a token budget.
2. Read `STRATEGY.md` at the repo root **if it exists**: the project's direction anchor (see
   `semanta-strategy`).

If the project is not indexed yet, `semanta ingest <path>` parses it on your machine and uploads
what it extracts, including symbol source bodies and indexed non-code files (see *What ingestion
uploads* below). Ask before ingesting a repository the user has not asked you to index.

## 1. Brainstorm

- Validate each proposed idea against `STRATEGY.md` (if present) before presenting approaches;
  don't pursue work that contradicts the stated direction or non-goals.
- `find_similar` with a snippet/description to surface prior art.
- `recall` for past preferences/learnings.

## 2. Plan

- Map the blast radius. Inside this checkout, grep. For callers in repositories you have not
  checked out, `resolve_dependencies` returns peers with `file:line`, project and edge kind. Read
  the response's `index_status` before relying on it.
- Record the chosen approach with `remember` (category `learning` or
  `fact`) so it survives the session.

## 3. Execute

- When prior intent may constrain the change, `recall` the relevant decisions with the resolved
  `project_id`. That searches the project's memories plus org-globals; your own project-less
  memories are a separate set, searched by omitting `project_id`.
- `get_definition` / `get_references` add context **when the callers may be outside this
  checkout**. Inside a repository you have open, grep the identifier. Graph rows give `file` as
  `path:line`, where the line is the caller's definition, not the call site.

## 4. Test

- See `semanta-tdd`. Retrieve test patterns only when you do not already know the nearest test.

## 5. Debug

- See `semanta-debug`.

## 6. Review

- `recall` the prior decisions that bear on the diff, when there are any to reconcile.

## 7. Closeout

- `remember` the durable learnings (root causes, decisions, gotchas). **This is yours to do**:
  no hook can judge what is durable.
- `create_handoff` with open tasks so the next session resumes cleanly
  (pass the same `project_id` you will use at the next `get_handoff`; handoffs match it exactly).
  When Semanta is installed as the Claude plugin, a hook already writes an *automatic*
  handoff on every compaction and session end (a digest of recent prompts and your last notes)
  and re-injects the latest one at the next session start. The hook takes its project id from
  `$SEMANTA_PROJECT_ID`, else `project_id` in `.semanta/config.json`, else none; use the same
  one, or your handoff and the hook's land in different scopes. Your explicit `create_handoff` is
  still the better one (it carries the open-task list the digest cannot infer), so write it
  when you can; the hook is the floor, not the ceiling. In CodeAF no hook runs, so that floor is
  not there: write the explicit `create_handoff` and name the open tasks in the turn.
- If you changed structure significantly and the project is indexed, suggest re-running
  `semanta ingest`.

## Principles

- **Fetch context when a question needs it; persist what is durable.**
- **Resolve `project_id` once, the first time any phase needs it** (recall, remember, a handoff),
  with `get_project_structure {}`, even if you skipped the bootstrap.
- **Memory is scoped.** Prefer project or user memories; reserve org-global (`scope:"org"`) for
  what every project should know. Recall with the same `project_id` you stored under (see
  `semanta-memory`).
- **Know what ingestion uploads** before you index a repository (below).

## Setup: what each command installs

When a user asks where Semanta's skills came from or how to get them, these are the paths:

| Command | Installs | Skills |
|---|---|---|
| `semanta install` | the `semanta` MCP server registration for Claude Code, plus hook scripts (unless the Claude plugin already provides them) | **none** |
| Claude plugin `semanta@nocturnium` (or `semanta rollout --skills --skills-source <repo>`) | all Semanta skills, subagents, hooks, and the MCP server | all |
| `semanta skills install [--scope user\|project]` | the skills your organization's server selects for this project, into `~/.claude/skills/<name>/` or `.claude/skills/<name>/` | a selected subset |
| `semanta rollout --tool codeaf --skills --skills-source <repo>` (or `semanta skills install --tool codeaf`) | all Semanta skills into `~/.codeaf/skills/<name>/` at user scope, or `<project>/.codeaf/skills/<name>/` at project scope | all |

`semanta skills install` leaves an existing skill file untouched, so re-running it does not pick up
newer versions; `--force` does, and overwrites local edits too. Check what arrived with
`ls ~/.claude/skills` (or the project's `.claude/skills`); plugin skills appear as
`semanta:<name>` in the skill list instead.

CodeAF reads `~/.codeaf/skills` and `<project>/.codeaf/skills` at every launch and copies
nothing from another tool's folder (`codeaf manual skills-from-other-tools`). The Claude plugin
and its hooks are Claude-only, so a CodeAF reader skips that row.

## What ingestion uploads

`semanta ingest <path>` parses locally, then uploads to your organization's Semanta server:

- each symbol's source body (functions truncated at 4 KB, declarations at 16 KB), signature, and
  file path and line span;
- relationships between symbols;
- text chunks built from those bodies, and the full text of indexed non-code files such as
  Markdown and SQL;
- project metadata: name, the absolute local path, git origin, branch, and commit.

`semanta ingest --dry-run --json <path>` prints the payload without uploading anything. The walk
skips files matched by `.gitignore`; anything else it indexes, including a secret committed in
source, is uploaded with the source.
Coordination-hub traffic (`agent_*` tools) stays on this machine.
