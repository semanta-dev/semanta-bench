# Status

Updated 2026-12-13. The first pilot was retracted (`invalid/hooks-contaminated-20261212/README.md`). Valid results are in `results/REPORT.md`: Q2 and Q1 (grep arm) are complete, the Q3 pilot is **interim** (Sonnet complete, GLM and DeepSeek still running).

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
| Tests (39) | `tests/`, `make test` |
| Executed grader for Q3 (runs the agent's code against a stub package) | `harness/grade.py` |

## Known problem outside this repo

`find_similar` and `find_similar_code` time out (15 s) on every project in the hosted org on 2026-12-12, while `search_symbols`, `get_definition`, `recall` and `get_project_structure` answer in under half a second. The runner's preflight refuses to start a Semanta arm on Q1 while this is true, so Q1 cannot test semantic search until it is fixed.

## Findings so far (see the report for numbers and intervals)

1. Q2: with no memory tool and a fresh checkout, 0 of 18 sessions found the decision (control holds). With Semanta notes and the routing block, 10 of 18. DeepSeek 6 of 6, GLM 4 of 6, Sonnet 0 of 6: Sonnet recalled every time but never saved.
2. Q3 (interim): a shell beats no shell (+25 points, interval +8 to +43). Semanta over grep: 0 points (interval -18 to +18). Sonnet called a Semanta tool in 2 of 40 Semanta-arm runs, GLM in 20 of 40, DeepSeek in 2 of 20 so far. The +13 lead for Semanta in the retracted pilot did not reproduce.
3. Q1: the grep baseline is near ceiling (68 of 72), so the task set leaves little room for a gain.

## Not built

Hidden-test grading (Q3 and Q1 grade by pattern or by answer match), containers, per-run upstream provider, model slots 4 to 7.
