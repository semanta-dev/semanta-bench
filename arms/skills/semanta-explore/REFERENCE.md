# semanta-explore: reference

What `SKILL.md` depends on but does not need inline. Read it once you have decided to make a
call; the routing decision does not need it.

## What comes back, and where the line points

Checked against the server implementation pinned in `distribution.json` (`source_contracts`).

| Tool and field | Location fields |
|---|---|
| `search_symbols` rows, `get_definition` | `file_path`, `start_line`, `end_line`, `project_id` |
| `resolve_dependencies` peers | `file` as `"path:line"`, `project`, `edge_kind`, `cross_project` |
| `get_references` `callers` / `callees` | `file` as `"path:line"`, `start_line`, `end_line`, `rel_type` |
| `get_call_hierarchy` `callers` / `callees` trees | `file` as `"path:line"`, `start_line`, `end_line`, `children` |
| `find_similar` at the default `detail: "summary"` | `path`, a truncated `snippet`; `start_line`, `file`, `end_line`, `project_id` when known |
| `find_reachable` | `path` as a list of `EntityRef`: `name`, `type`, `file_path`, `start_line`, `end_line`, `rel_type`; `found`, `count`, `max_depth` |
| `get_security_sinks` `sinks[]` | `name`, `type`, `file_path`, `start_line`, `end_line`, `language`, `project_id`, `matched` (the terms that hit) |
| `detect_patterns` `patterns[]` | `name`, `description`, `repos[]`, `evidence[]` |
| `get_conventions` `conventions[]` | `name`, `summary`, `primary_language`, `frameworks[]` |
| `find_cross_project_examples` | `examples[]` with `name`, `type`, `file_path`, `start_line`, `end_line`, `language`, `project_id`; plus `cross_project_dependents[]` / `cross_project_dependencies[]` whose fields are the Go names (`PeerName`, `PeerFilePath`, `PeerStartLine`, `EdgeKind`, `Direction`) — this type carries no json tags |
| `find_similar_code` `results[]` | the `find_similar` summary shape (`id`, `name`, `kind`, `path`, `signature`, a truncated `snippet`, `score`), plus `chunks` when the chunk store is wired |
| `check_consistency` | `conflicts[]` (`ecosystem`, `name`, `version_count`, `versions[]` with `version` and `projects[]`) and `unpinned[]`; `count` counts conflicts |
| `get_decisions` `decisions[]` | `id`, `agent_slug`, `decision`, `surface`, `generation_id`, `reasons_version`, `decided_at`, `reasons_shown`; plus `basis_effectiveness[]` and `effectiveness_window_days` |

- The line on a graph row is the **definition** of that caller or callee. The graph records no
  call site, so open the file and search the body for the call.
- A row with no known span has a bare path in `file` and no line keys.
- `get_call_hierarchy` depth defaults to 2 and is capped at 5; a larger value is lowered silently.
- Retrieval results carry `index_status` (the age and scope of the index that answered). Read it,
  or `last_ingest_at` from `get_project_structure`, before trusting an edge.
- All eight `analysis` tools carry that same `index_status` block, with `absence_authoritative:
  false`: an empty answer is never proof of absence, only the absence of an answer from this index.
- The two digest tools (`detect_patterns`, `get_conventions`) read a digest that is **empty until
  offline synthesis has run**. Their `note` says which case it is, so read it: "the org has no
  conventions" and "synthesis has not run" are different answers, and an empty list is not the
  first.
- `get_decisions` echoes a `project_id` you pass without applying it (decisions carry no project
  column), and its `project_id_note` says so. Do not read a scoped answer there as scoped.

## `project_id`, per tool

| Tool | Pass `project_id`? |
|---|---|
| `recall`, `find_memories`, `list_memories`, `remember` | **yes, when the memory is about this project.** It switches the searched set: with it, that project's memories plus org-globals; without it, your own project-less memories plus org-globals. The two sets share only the org-globals. |
| `find_similar`, `search_symbols`, `get_definition` | **usually**: it narrows lookup to this repository; omitted, every indexed project is searched |
| `get_references`, `get_callees`, `get_call_hierarchy`, `trace_path` | **no, when the question is cross-repo**: a value confines the traversal to one project |
| `resolve_dependencies` | **only to disambiguate** which source symbol you mean; peers are org-wide either way |
| `find_reachable`, `find_cross_project_examples` | **cross-repo by default**: omit it for the org-wide route or to find examples in other projects; `find_cross_project_examples` uses a value to **exclude** your own project |
| `get_security_sinks`, `detect_patterns`, `get_conventions`, `find_similar_code`, `check_consistency` | **usually**: it narrows to one repository; omitted, the whole org is searched |
| `get_decisions` | **never narrowed by it**: the value is echoed, and `project_id_note` says decisions are org-wide |

`search_symbols` rows carry `project_id`, so a symbol lookup can also hand you one.

### Silent failure modes

- **Memory with an unknown id** matches no project memories and returns org-globals only. The
  response's `SCOPE:` note says which set was searched; there is no error.
- **Graph tools with an unknown id** return an empty result with no error, both for a value that
  is not a UUID and for a UUID of a project you do not have. An empty call tree then reads as
  "nothing calls this", the false-absence conclusion the skill exists to prevent.

If you cannot resolve an id, omit the key. Being unscoped is visible; being mis-scoped is not.

## Where the numbers come from

These are Semanta's internal measurements, recorded so the claims in `SKILL.md` can be checked.
They describe the index and ranking at the time, not your organization's index today.

**Retrieval baseline, 2026-07-25** (111 gold questions: 90 positive and 21 about things the code
does not contain). Two arms: a bare `find_similar` call, which is what these skills tell you to
make, and the full chat pipeline (rerank, graph, fusion). Recall at 5:

| Question shape (n) | Bare `find_similar` | Chat pipeline |
|---|---|---|
| Vocabulary mismatch (16), the `find_similar` escape | 0.50 | 0.42 |
| Spans services (23), nearest proxy for the cross-repo escape | 0.24 | 0.28 |
| Names the symbol (27), which you would grep | 0.60 | 0.62 |
| All positive (90) | 0.44 | 0.47 |

- On vocabulary mismatch the right file is outside the top five about half the time, so a hit is
  a lead to confirm, never an authority.
- The multi-service stratum is the weakest positive result. The cross-repo escape is a claim about
  grep (with no checkout there is nothing to search), not about graph accuracy.
  `resolve_dependencies` has not been benchmarked directly.
- On questions about absent things, both arms answered 15 of 21 correctly and leaked a plausible
  wrong answer 6 times. That is why absence is proved with grep.

**Why the graph can be wrong about absence.** A re-ingest adds and updates entities; a symbol
removed from the source is not removed from the graph by that ingest. Project-level soft deletion
exists, but it hides a whole project, not a deleted symbol. So the graph can keep a dead caller,
and it misses anything written since the last ingest.

**How often the escapes apply.** A census of 4,803 tool calls from 142 agent transcripts
(2026-07-25) found about 383 moments matching the escape shapes a command string can reveal. Of
those, 166 were absence questions, which route to grep. The Semanta call budget that remains is
between 1 call in 155 (a hard count of caller-discovery searches) and 1 in 22 (crediting about a
third of multi-repository commands, a judgement). Decision-history questions leave no trace in a
command string and are not in either number.

## Known gaps

- No behavioural A/B has measured this guidance yet. Treat the routing rule as a claim about
  where each tool is reliable, not as evidence that following it improves task success.
- Index freshness varies by project. Check it per call rather than trusting any date recorded here.
