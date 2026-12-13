---
name: semanta-explore
description: "Explore code with the hosted Semanta graph when a grep would be inconclusive: finding callers in repos you have NOT checked out, searching when you do not know the identifier to search for, or handling an 'is this used anywhere?' claim safely. Do NOT use when you already know the exact token and the code is in this checkout: grep is faster, exact, and free."
---

# Semanta Explore

Tools are written here by their bare name (e.g. `find_similar`); your MCP client may prefix them
(`mcp__semanta__find_similar`, or `mcp__plugin_semanta_semanta__find_similar` for the Claude
plugin). Match by the trailing name. A CodeAF session carries none of these tools: see
`## CodeAF` below.

## Route the question before you reach for a tool

For a bug, `semanta-debug` owns the task and borrows only this skill's lookup recipe. For
test-first work or test-pattern discovery, `semanta-tdd` owns it. Reuse a resolved `project_id` and
earlier results; do not bootstrap twice.

Ask one thing, answerable in a second:

> **Do I already know the exact string to search for, and is the code in this checkout?**

**YES: use grep or Read. Do not call Semanta.** An exact token beats semantic retrieval and costs
no round trip.

**NO: there are five escapes. The first row is not one of them.**

| Shape | Call | Why grep loses |
|---|---|---|
| Exact symbol, this checkout, as it is now | LSP, Serena, or grep, not Semanta | the graph reflects the last ingest, never the working tree |
| I know the concept, not the vocabulary | `find_similar`, then grep inside the top hits | there is no term to grep for |
| The answer is in a repo I have not checked out | `resolve_dependencies` | there is no local tree to search |
| I want the reasoning, not the code | `recall` with `project_id` | git log records what changed, never why |
| The question is about a route, a risk or an org-wide convention, not one file | the `analysis` group: eight read-only tools, below | the answer is a multi-hop path or an abstraction across many files, and no single line states it |
| Is this used nowhere? | **grep every checkout; do not trust Semanta** | grep is the authority here |

**A tool named here but missing from your tool list is hidden, not gone, on a client that reaches
the bridge.** The bridge advertises a trimmed catalog by default. `resolve_dependencies`, `get_definition`, `search_symbols`,
`trace_path` and the rest are callable through
`semanta_call {"name": "<tool>", "arguments": {...}}`; `semanta_list_tools` lists them and
`semanta_describe` returns one tool's schema. Use `semanta_call` before concluding a tool is
unavailable.

### Two invariants

1. **A result is a pointer, not a quote.** Open the file before you cite it. If the path or line
   does not match the tree, the index is stale: say so, fall back to grep, and suggest
   `semanta ingest <path>`. Never quote the stale snippet.
2. **Never claim absence from the graph.** The graph can keep a symbol after it is deleted from
   the source and miss one added since the last ingest, and an empty result is also what a wrong
   `project_id` returns. On an internal benchmark, questions about things the code does not
   contain were answered wrongly 6 times in 21 by both retrieval arms (`REFERENCE.md`). Prove
   absence with grep across every relevant checkout and **name the trees you searched**.

### Freshness

Retrieval results carry an `index_status` block with the age and scope of the index that answered.
`get_project_structure` also returns `last_ingest_at` per project. Read one of them before you
trust a graph answer; when the index is older than the code you are asking about, say so and grep.

## The `analysis` group: eight read-only questions about already-indexed code

A second group, `analysis`, answers questions a single grep cannot: a route through the call
graph, a risk that shows up only as a name pattern across an org, a convention no one file states.
All eight are read-only, they never write, and each carries the same `index_status` block as the
retrieval tools above — so an empty answer is never proof, only the absence of an answer from this
index. They answer about code the org has **already indexed**; none of them reads a binary,
an archive, an APK or an IPA. Field and response details are in `REFERENCE.md`.

Use this group when the question is a **route, a risk, or an org-wide convention** rather than a
line in one file. Do **not** use it when a grep in the checkout you have open answers the
question: the graph reflects the last ingest, grep reflects the tree.

| Tool | Answers | Use this when / do not use it when | Does NOT claim |
|---|---|---|---|
| `find_reachable` | whether one indexed symbol can reach another, and by what route (`from`, `to`, `max_depth`) | use when the shape is entry-point-to-sink and the answer is a multi-hop path; do not use for the textual callers of one name, which grep gives you | a route missing within `max_depth` is not "unreachable", and the reply says so |
| `get_security_sinks` | indexed symbols whose **names** look like dangerous call sites (exec, raw SQL, deserialization, filesystem writes), ranked by how many of your terms they matched (`query`, `limit`) | use to shortlist risky call sites before reading them; do not read it as data flow | **a name-and-kind query over the entity index, not taint analysis** — no flow is tracked, no inference past names and kinds |
| `detect_patterns` | the org's precomputed Org-Patterns Digest: named conventions that hold across many files (`query`, `project_id`) | use when the pattern is an abstraction no single file states | when synthesis is off the digest is **empty on purpose**, and the reply says so rather than reading as "the org has no conventions" |
| `get_conventions` | the per-repository profile digest: each repo's summary, primary language and frameworks (`project_id`) | use to match local style before writing code in a repo you have not read | same empty-on-purpose digest; absence is synthesis not having run, not an org with no conventions |
| `find_cross_project_examples` | how a symbol is used in **other** projects of the org (`symbol`, `project_id` to exclude your own) | use to copy a working call site instead of inventing one, when the caller's repo does not have one | an empty result is "none indexed" — the cross-project graph is edge-based, so a consumer ingested before its library leaves edges missing |
| `find_similar_code` | already-indexed code close to a description or to a named symbol (`query`, `top_k`) | use when you can only describe the shape; do not use when you know the identifier, grep it | inert when no embedder or vector store is configured, and it says so; a hit is a lead, not a quote |
| `check_consistency` | where the org disagrees with itself on dependency versions: one package at more than one version, and versions that pin nothing (`project_id`, `ecosystem`) | use to see a version skew across indexed projects before you add a dependency | **a report, not a fix, and it never writes**; names and versions only, never paths or manifest contents |
| `get_decisions` | the decisions agents recorded in this org, with the per-basis accept/reject effectiveness of the reasons shown (`limit`) | use to inherit the reasoning behind a past choice instead of repeating the mistake | a read of what the decision loop already records; `project_id` is echoed, not applied — decisions are org-wide |

Two things hold for the whole group. First, every one of the eight is read-only: none writes, and
none fixes anything it reports (`check_consistency` names a conflict, it does not resolve it).
Second, every answer carries `index_status` with `absence_authoritative: false`, the same rule as
the retrieval tools: **never claim absence from an empty analysis answer.** Confirm it with grep
across every relevant checkout and name the trees you searched.

## CodeAF

A CodeAF session carries no Semanta retrieval tool. CodeAF serves its own catalog and has no
path for a server you supply, so `find_similar`, `resolve_dependencies` and `recall` cannot be
called there (`codeaf manual accounts`) — and neither can the eight `analysis` tools. There is no
group name to select, no endpoint to register and no tool call to make: this is a gap in CodeAF,
not a setting on this side, and it does not change until CodeAF ships Semanta in its catalog.
Until then, do not claim an end-to-end CodeAF call to any of them. The `semanta` CLI stays
available in the shell for its own jobs (`semanta ingest`, `semanta review`), but it answers no
retrieval question.

The routing rule then collapses to its first row: grep the checkout. That row was always
the authority for absence, and in a CodeAF session no graph claim can be made either way.

One kind of work still earns a hand-off: a wide, mechanical exploration, such as the same
grep sweep over many packages. Give that sweep to `propose_task` and read what lands with
`tasks` (`codeaf manual tasks`). The worker gets its own copy of the folder and reports
back, so a sweep that would fill this context does not.

No plugin hook fires in CodeAF: nothing reads `.semanta/config.json` for you there, and no
continuity hook runs.

## When NOT to use this

- **You know the identifier.** "Which line sets `marketplaceInstallVisibility`?" is one grep.
- **The token is in the file you already have open.** Read it.
- **You need proof of absence.** See invariant 2.
- **Build, test, git, or log output.** Semanta indexes code, not your terminal.

These escapes are a small share of a session: an internal census found roughly 1 call in 20 to
1 in 150 tool calls matched them. That is correct routing, not underuse.

## `project_id`: where it comes from and where to leave it off

Resolve it once per session with `get_project_structure {}` and match `name` or `path` to your
repository. `.semanta/config.json` may also carry a `project_id` (the `semanta` CLI and the Claude
Code continuity hook read it; nothing in a CodeAF session does); the MCP tools do not read that
file, so pass the id yourself.

The rule differs by tool:

- **Memory** (`recall`, `find_memories`, `list_memories`, `remember`): `project_id` selects which
  memories you search; it does not narrow them. With it: that project's memories plus org-globals.
  Without it: your own project-less memories plus org-globals. See `semanta-memory`.
- **Code search** (`find_similar`, `search_symbols`, `get_definition`): passing it narrows to this
  repository; omitting it searches every indexed project in the org.
- **Call graph** (`get_references`, `get_callees`, `get_call_hierarchy`, `trace_path`): **leave it
  off when the question is cross-repo.** A value confines the traversal to one project; omitted, it
  stays org-wide, which is what a blast-radius question needs.
- **Analysis** (`find_reachable`, `get_security_sinks`, `detect_patterns`, `get_conventions`,
  `find_cross_project_examples`, `find_similar_code`, `check_consistency`): **pass it to scope the
  answer to one repository**; omit it for the org-wide answer. Two exceptions: `find_reachable`
  explores org-wide when you leave it off, and `get_decisions` **echoes** `project_id` without
  filtering — decisions are recorded org-wide, so setting it never narrows the read.
- **Never invent one.** An unknown id returns org-globals only on memory tools and an empty result
  with no error on graph tools, which reads as "nothing calls this". If you cannot resolve it, omit
  the key.

## Worked example 1: vocabulary mismatch

**Question:** "Why does signup return 202 waitlisted instead of creating an account?" The symptom
words are `waitlist` and `202`; the causal token is `coming_soon`. You cannot grep for a word you
do not have.

```jsonc
find_similar {
  "query": "signup returns waitlisted instead of creating the account when the free plan is unavailable",
  "project_id": "<resolved id, or omit the key>",
  "top_k": 10
}
// Rows carry `path`, a truncated `snippet`, and `start_line` / `file` ("path:line") when the
// index knows the span. The snippet is a lead, not the answer.
```

```bash
grep -rn 'coming_soon' internal/httpapi/
# server.go:1592  if freePlan.Availability == "coming_soon" {
# oauth.go:440        if freePlan.Availability == "coming_soon" {
```

**Answer:** two gates, the form path and the OAuth path. Fixing only the first leaves OAuth signups
waitlisted. `find_similar` started a search grep could not start; grep confirmed it. On the same
benchmark the right file was in the top five only about half the time for this question shape, so
if the top hits look wrong, drop to grep rather than calling again.

## Worked example 2: cross-repo, no checkout

**Question:** "What is the authority on MCP tool-group names?", asked in a repository where the
answer does not live.

```jsonc
resolve_dependencies { "symbol": "validMcpToolGroups", "direction": "both", "limit": 20 }
// Peers across every indexed project, each with `file` as "path:line", project, and edge kind.
// An ambiguous bare name returns candidates; pass a full moniker or a project_id then.
```

This earns its call because there is no local tree to search, not because the graph is right. Check
freshness before you believe a cross-repo edge, and when a peer names a repository you do have,
confirm it there. An empty result is "none indexed", not "none exists".

## Once you have decided Semanta is the right tool

1. **Orient**: `get_project_structure` for the project list, the `project_id`, and `last_ingest_at`.
2. **Find by meaning**: `find_similar`, then confirm each hit in the tree.
3. **Find by name**: `search_symbols` or `get_definition` for a repository you do not have open.
4. **Connections**: `get_references` for one hop, `get_call_hierarchy` for callers transitively,
   `get_callees` for what a symbol reaches, `get_entity_graph` for non-call neighbours.
5. **Trace**: `trace_path` between two symbols. "No path found" is bounded by depth and the index.
6. **Analysis**: the eight `analysis` tools, above, for a route, a risk, or an org-wide
   convention. Same rule on absence: never claim it from an empty answer.

Graph rows give `file` as `path:line`, where the line is the **definition** of the caller or
callee, not the call site. Open that file and search the body for the call. Field details are in
`REFERENCE.md`.

## Tips

- Start broad (similarity, structure), then narrow (definition, references).
- Persist what you learn with `remember`, passing the resolved `project_id` so it is stored as a
  project memory; omit the key if you never resolved one, and it is stored as your own.
