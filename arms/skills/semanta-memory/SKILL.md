---
name: semanta-memory
description: "Use before answering anything from Semanta memory: what a project decided, a past root cause, a preference, or where the last session left off; and before storing a durable fact. Explains which project_id to pass, because recall with and without it searches different memories and a wrong choice returns the wrong answer."
---

# Semanta Memory

Semanta gives every organization persistent memory that survives sessions, scoped to
org, project, or user. Tools are written here by their bare name (e.g. `remember`); your MCP client
may prefix them (`mcp__semanta__remember`, or `mcp__plugin_semanta_semanta__remember` for the Claude
plugin). Match by the trailing name. In CodeAF neither prefix appears, because it takes no
user-supplied MCP server. The CodeAF section below says what replaces them.

## CodeAF: two memories, and which one a fact belongs in

CodeAF carries its own memory. It is not Semanta's. Keep the two apart:

- **Semanta's hosted memory** is your **organization's** shared memory, scoped org, project or
  user. Everything above and below this section is about it.
- **CodeAF's own memory** is this **machine's** and this **project's** durable facts. `/remember
  TEXT` keeps one thing, `/memory` or `/memories` opens the memory place, `/memory QUERY` or
  `/memories QUERY` prints matching memories, and `/forget QUERY` drops the best match (`codeaf
  manual what-i-remember`). Its scopes are a closed three and **none of them is an organization**:
  **you** (true everywhere), **this project**, and **this machine**. Everything remembered on the
  machine lives in one file, `~/.codeaf/graph.db`.

**A CodeAF session has no Semanta MCP tools.** CodeAF takes no user-supplied MCP server, so
`semanta serve` cannot be attached there, `mcp__semanta__*` never appears, and no `remember`,
`recall`, `find_memories` or `create_handoff` reaches the belt. Semanta's memory is reached through
the `semanta` CLI instead: `semanta handoff read` prints the latest handoff, `semanta handoff
context --goal "<goal>" --project <id>` prints the memories, ledgers and code chunks the hosted
graph holds for that goal, and `semanta handoff write --notes-file -` writes one.

Which store a fact belongs in:

| The fact | Store it in |
|---|---|
| True of every project in the organization ("we deploy on GCP") | Semanta, `scope:"org"` |
| True of one codebase, for everyone in the org | Semanta, with its `project_id` |
| Your own working preference | Semanta, `scope:"user"` |
| A durable fact about this machine, or this folder only | CodeAF `/remember`, never a Semanta org scope |
| A conclusion one turn must not lose before the next compaction | CodeAF `track` and `recall` (working state, not memory; `codeaf manual what-i-can-do`) |

On CodeAF's Lean prompt profile there is no `remember` verb and no memory block at all (`codeaf
manual models-and-cost`). Nothing is saved for the model there, so tell the person the fact instead
of assuming it was kept.

The two memories can answer differently about one subject, and an empty result from either is not
evidence about the other. Say which store you read.

## Scopes: where a memory is stored

`remember` picks the scope from `scope` and `project_id`:

| Call | Stored as | Who reads it back |
|---|---|---|
| `scope:"org"` | org-global | everyone in the org, from either read scope below |
| `project_id` set, with no `scope` or `scope:"project"` | project memory | anyone who recalls with that `project_id` |
| no `scope` and no `project_id`, or `scope:"user"` | user memory | only you, and only when you recall without `project_id` |
| `scope:"project"` without `project_id` | user memory; the reply carries a note saying so | as above |

With `scope:"user"` a `project_id` is dropped. A call authenticated by an API key with no user
stores a user-scope request as org-global, and the reply says so.

Choose deliberately: org-global only for what is true of every project ("we deploy on GCP");
project for facts about one codebase, the usual case; user for your own preferences.

## Recalling

`recall`, `find_memories` and `list_memories` search **one of two sets that share only the org-globals**, and `project_id`
chooses which. It switches the set; it does not narrow one.

- **With `project_id`**: that project's memories plus org-globals.
- **Without `project_id`**: your user memories (everything you stored without a project, from any
  repository) plus org-globals. Project memories never appear here, including ones you wrote.

`include_global: false` drops the org-global part of either set. Because the sets differ, an empty
result from one does not mean the topic was never recorded: search the other before saying so.
Each response carries a `SCOPE:` note naming the set it searched.

Resolve the id with `get_project_structure {}` and match `name`/`path` to your repository. Never
invent one: an unknown id matches no project memories and returns org-globals only, with no error.

- `recall` / `find_memories`: text search over memory content, ranked by priority and recency.
  Phrase queries with words you would expect in the stored text.
- `list_memories`: browse by category, priority, or recency. It returns a page (`limit`, default
  50), so its length is a sample size, not a total.
- `get_session_context` pulls memories, ledgers, and code chunks for a goal within a token budget.
  Call it only when the goal lacks file context or needs prior-session context, and pass the same
  `project_id` you use for recall. For a known token in this checkout, use grep or Read.

## Storing

- `remember` with a `category`: `preference` (how the user likes to work), `fact` (a durable
  project truth), `learning` (an insight from a session), or `relationship` (ownership).
- `suggest_memory` when unsure it is worth keeping; the server stores it only at `confidence` 0.7
  or above.
- `extract_memories` distills memories from conversation text only when your org has an LLM
  provider configured; otherwise it stores nothing and says so. Use `remember` instead.

## Session continuity

- `create_handoff` at session end with a summary and open tasks; `get_handoff` at the next start.
- Handoffs and ledgers match `project_id` **exactly**: a handoff written with an id is returned only
  for that id, and one written without an id only when you pass none. There is no org-global union
  and no per-user filter: anyone in the org reading that project gets the latest handoff.
- In Claude Code the plugin's `semanta-continuity.sh` hook writes an automatic handoff on `PreCompact`
  and
  `SessionEnd` and prints the latest on `SessionStart`. It takes the project id from
  `$SEMANTA_PROJECT_ID`, else `project_id` in `.semanta/config.json`; with neither it uses the
  no-project scope. Use the same id in your explicit `create_handoff`, or the two land in different
  scopes. Treat an injected handoff as a pointer: verify what it names before acting on it.
  Disable with `SEMANTA_CONTINUITY=0`. Nothing fires this under CodeAF, which has no hook events:
  write a handoff with `semanta handoff write --notes-file -` and read it with `semanta handoff read`.

## Hygiene

- Prefer specific, durable statements over transient ones.
- Do not store secrets or anything the repository already records.
- `forget` outdated memories. `maintain_memories` decays or prunes stale ones; it defaults to a
  dry run, so read its preview before running it with `dry_run: false`.
