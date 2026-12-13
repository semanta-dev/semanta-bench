---
name: semanta-debug
description: "Knowledge-driven debugging with the hosted Semanta graph. Use when the failure's vocabulary does not match the code's vocabulary, when the blast radius crosses repos you have not checked out, or to check whether this bug has bitten before. Do NOT use when you already have the failing symbol and the code is in this checkout: grep the stack trace, it is exact and instant."
---

# Semanta Debug

Tools are written here by their bare name (e.g. `recall`); your MCP client may prefix them
(`mcp__semanta__recall`, or `mcp__plugin_semanta_semanta__recall` for the Claude plugin). Match by
the trailing name. CodeAF has neither prefix, because it takes no user-supplied MCP server, so the
hosted tools are not on its belt (see CodeAF below). Response fields, `project_id` details, and the
measurements behind the claims here are in `REFERENCE.md` beside this file.

## Route the question before you reach for a tool

For a bug, this skill owns the task and borrows only `semanta-explore`'s lookup recipe. Reuse a
resolved `project_id` and earlier results; do not bootstrap twice.

> **Do I already know the exact string to search for, and is the code in this checkout?**

A stack trace hands you `file:line`. That is a YES: **grep or Read it; do not call Semanta.** Most
debugging is this.

**NO: five escapes, in the order they pay off during a bug hunt.** The first row is not one.

| Shape | Call | Why grep loses |
|---|---|---|
| Where is this symbol defined or referenced in this checkout now | LSP, Serena, or grep, not Semanta | the graph is as old as the last ingest |
| Has this bitten us before? | `recall` with `project_id` | nothing local records why a past fix was made |
| The symptom words are not the code's words | `find_similar`, then grep inside the hits | there is no term to grep for |
| The blast radius crosses a repo I have not checked out | `resolve_dependencies` | there is no local tree |
| Can this untrusted entry point reach that dangerous write? | `find_reachable`, then read the route; `get_security_sinks` to shortlist the risky sites by name | the answer is a multi-hop path through the call graph, not a line in one file |
| Is this called from nowhere, is it dead? | **grep every checkout; do not trust Semanta** | grep is the authority here |

`find_reachable` and `get_security_sinks` are read-only and carry `index_status` with
`absence_authoritative: false`: a route missing within the depth you asked for is not proof the
route does not exist, and `get_security_sinks` matches symbol **names** — it is not taint analysis,
so a hit is a site to read, not a confirmed bug. Field details are in `REFERENCE.md`.

A tool named here but missing from your tool list is hidden, not gone: call it through
`semanta_call {"name": "<tool>", "arguments": {...}}`. CodeAF has no MCP tool surface, so it has no
`semanta_call`; the CodeAF section gives the CLI that stands in.

### Two invariants

1. **A result is a pointer, not a quote.** Open the file before you cite it.
2. **Never conclude "nothing calls this" from the graph.** The graph can keep a deleted caller and
   miss a new one, and a wrong `project_id` also returns empty. Prove it with grep across every
   relevant checkout and **name the trees you searched**. A wrong "nothing writes this" propagates
   straight into a design decision.

## When NOT to use this

- **You have a stack trace.** It contains the file and line. Grep it.
- **A test failure names the assertion.** Read the test.
- **You are reading build, test, or log output.** Semanta indexes code, not your terminal.
- **You want to prove something is unused.** Grep is the authority.

## Loop

1. **Reproduce first.** Never fix what you cannot observe.

2. **Has this happened before?** Only when the bug is not already explained by what you have.
   Resolve the project once with `get_project_structure {}` (match `name` or `path` to your
   repository; note `last_ingest_at`), then:

   ```jsonc
   recall { "query": "quota override not clearing, stale limit after admin reset",
            "project_id": "<resolved id>", "limit": 10 }
   ```

   With `project_id` you search that project's memories plus org-globals; without it, your own
   project-less memories plus org-globals. The two sets share only the org-globals, so if the scoped call finds
   nothing, re-call without `project_id` before concluding there is no record. If you cannot
   resolve an id, omit the key; an invented one silently returns org-globals only.

3. **Locate the suspect.** If the trace named it, grep. If not, `find_similar` on the behaviour,
   then confirm the hit in the tree. Treat every hit as a candidate; if the top hits look wrong,
   drop to grep instead of calling again.

4. **Map the blast radius** when callers may be outside this checkout: `get_call_hierarchy` (who
   calls this, transitively) and `get_callees` (what it calls); `get_entity_graph` for non-call
   dependencies; `trace_path` to connect a symptom to a suspected source. **Leave `project_id` off
   here**: a value confines the traversal to one project, which hides cross-repo callers. Read the
   `index_status` in the response (or `last_ingest_at`) before you believe an edge; a stale graph
   returns confident, wrong edges. If it is stale, say so and grep.

5. **Form and test a hypothesis** with the smallest change that would prove or disprove it.

6. **Verify the fix**: re-run the failing test, then check the call sites from step 4.

7. **Persist the root cause** with `remember` (category `learning`, the resolved `project_id`):
   symptom, root cause, and fix, so the next occurrence is instant.

## Worked example: blast radius before you change a shared method

**Question:** "Who implements `ClearOverride`, and is there exactly one audit writer for it?" The
interface lives in a shared library while the bug reproduces in a service, so callers may be
outside the tree you have open.

```jsonc
get_call_hierarchy { "symbol": "ClearOverride", "depth": 2 }   // no project_id, deliberately
get_callees { "symbol": "ClearOverride" }
```

Graph rows give `file` as `path:line`, where the line is the caller's or callee's **definition**,
not the call site. The graph resolves you to the right files; you land the lines yourself:

```bash
grep -rn 'ClearOverride' --include='*.go' semanta-shared/ | grep -v '_test'
# store/store.go:789            interface
# store/postgres/billing.go:480 postgres implementation
# store/postgres/billing.go:845 the single-writer invariant, in a comment
# store/memory/billing.go:357   in-memory implementation
```

**Answer:** two implementations behind one interface, and the single-writer invariant is a comment
in the postgres file. Changing the postgres implementation without the in-memory one makes the
fakes drift from production. The comment that answers the question is something neither tool
surfaces from the symbol name: read the file.

> Point the graph at a concrete method or function. An interface method declaration resolves but
> reports no callers; the implementations carry the edges.

## CodeAF

A CodeAF session reads this skill from `.codeaf/skills/`, and the method above does not change. Four
things around it do:

- **No plugin hooks and no `Monitor`.** CodeAF has no Claude Code hook events, so `semanta-remind`,
  `semanta-receipt` and the continuity handoff never fire. Nothing nudges you toward the graph and
  nothing writes a handoff for you: make the `recall` call yourself, or say plainly that the graph
  was not consulted.
- **No hosted MCP tools on the belt.** CodeAF takes no user-supplied MCP server, so `mcp__semanta__*`
  and `mcp__plugin_semanta_semanta__*` do not exist there, and `semanta_call` is not available
  either. What the holdout tools would answer is reached through the `semanta` CLI or not at all:
  - `semanta status` for connectivity and the active org,
  - `semanta handoff context --goal "<the bug>"` for the memories, ledgers and code chunks the
    graph holds,
  - `semanta handoff read` for the last handoff,
  - `semanta hub doctor` for the coordination hub when more than one agent is on the tree.
- **A CodeAF task works in its own copy of the folder**, and a quick task works in place (`codeaf
  manual how-tasks-run`). A `path:line` you read inside a task can differ from the one a sibling
  task sees, so confirm the path in the copy you are standing in before you quote it.
- **What was already tried.** `track` records one piece of working state with the evidence that
  produced it, and `recall` shows the current block (beliefs, open items, done), so a hypothesis and
  the command that killed it survive a compaction (`codeaf manual what-i-can-do`). It lasts for this
  conversation only. A root cause worth keeping for the organization still goes to Semanta, through
  the CLI above.

## Notes

- If a returned path or line does not match the tree, the index is stale. Say so, fall back to
  grep, do not quote the stale snippet, and suggest `semanta ingest <path>`.
- Prefer the call graph over guessing about reachability, and confirm every edge you rely on.
