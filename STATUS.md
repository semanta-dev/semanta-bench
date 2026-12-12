# Status

Updated 2026-12-12. **There are no valid benchmark results in this repository yet.** The first pilot was retracted: see `invalid/hooks-contaminated-20261212/README.md`.

## Built

| Piece | Where |
|---|---|
| Arms: bare, grep, semanta, semanta with routing block | `arms/` |
| Runner: pinned model ids, id check, tool-call and tool-error recording, routing block, server preflight | `harness/run.py` |
| Isolation: empty Claude Code config per session, whitelisted environment, abort on non-built-in plugin | `harness/run.py` |
| Isolation canary with a control that must fail | `harness/canary.py` |
| Q3 version pinning, 4 tasks | `tasks/q3/` |
| Q1 code search, 12 tasks on `caddyserver/certmagic` at a pinned commit | `tasks/q1/` |
| Q2 shared context, 6 tasks, two workspace conditions, random per-run secret | `tasks/q2/`, `harness/run_q2.py` |
| Grader (comments stripped), Wilson interval, paired bootstrap, report generator | `harness/` |
| Tests | `tests/`, `make test` |

## Known problem outside this repo

`find_similar` and `find_similar_code` time out (15 s) on every project in the hosted org on 2026-12-12, while `search_symbols`, `get_definition`, `recall` and `get_project_structure` answer in under half a second. The runner's preflight refuses to start a Semanta arm on Q1 while this is true, so Q1 cannot test semantic search until it is fixed.

## Not built

Hidden-test grading (Q3 and Q1 grade by pattern or by answer match), containers, per-run upstream provider, model slots 4 to 7.
