## Semanta MCP: route the question before you call

If no `semanta` MCP server is connected, ignore this section. Tools are named here bare; your client
may namespace them (`mcp__semanta__find_similar`); match the trailing name.

Before any code-search call ask: **do I already know the exact string to search for, and is the code
in this checkout?**

**YES → grep. Do not call Semanta.** An exact token beats semantic retrieval and costs no round trip.
Same for build, test and git questions: Semanta indexes code, not your terminal.

**NO → there are exactly four escapes (and one non-escape, first row):**

| Situation | Do this | Why grep loses |
|---|---|---|
| Exact symbol, this checkout, as it is now | LSP or grep, not Semanta | the graph is as old as the last ingest |
| I know the concept, not the identifier | `find_similar`, then grep inside its top hits | there is no string to grep for |
| The code is in a repo I have not checked out | `resolve_dependencies` | there is no local tree to search |
| I want the reasoning, not the code | `recall` (pass `project_id`) | git log records what changed, never why |
| "Is this used nowhere?" | **grep every checkout, do NOT trust Semanta** | grep is the authority here, the graph is not |

Two invariants:

1. **A result is a pointer, not a quote.** Open the file before citing it. If the path is gone, the
   index is stale; say so and grep instead.
2. **Never claim absence from Semanta.** Deletions are not tombstoned, so the graph can keep a dead
   caller and miss a live one. Prove absence with grep and name the trees you searched.

`project_id` is not on disk. `get_project_structure {}` returns it plus `last_ingest_at`; check
age before trusting an answer. Never invent an id: a bogus one returns empty with no error, which
reads as false absence. Pass it to `recall`; omit it on graph tools when the question is cross-repo.

Expect this to fire on a small slice of a session, roughly 1 call in 20 to 1 in 150.
That is correct routing, not underuse.
