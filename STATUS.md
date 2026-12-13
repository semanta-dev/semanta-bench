# Status

Updated 2026-12-13. The first pilot was retracted (`invalid/hooks-contaminated-20261212/README.md`). Valid results are in `results/REPORT.md`. Q3, Q2 and Q1 are complete at pilot scale.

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
| Tests (60) | `tests/`, `make test` |
| Executed grader for Q3 (runs the agent's code against a stub package) | `harness/grade.py` |

## Server fault found and fixed during this work

`find_similar` timed out on every project because `milvus-minio` could not pull its image (the upstream `minio/minio` images were withdrawn), so Milvus crash-looped for 54 days. Fixed on 2026-12-13 by pointing the subchart at `pgsty/minio` (branch `fix/milvus-minio-image` in `terraform-sideprojects`). The Q1 project was re-embedded afterwards. The runner's preflight stays in place so an arm never runs against a failing tool.

## Findings

Copied from the headline of `results/REPORT.md` by `harness/update_status.py` (`make status`). Do not edit by hand: a test fails if this block and the report disagree.

<!-- FINDINGS:START -->
- **Q5 cross-repo, a1-grep:** mean F1 0.00, exact answers 0 of 42, 0.00 invented items per answer.
- **Q5 cross-repo, a2-semanta:** mean F1 0.66, exact answers 27 of 42, 0.00 invented items per answer.
- **Q5 cross-repo, a3-semanta-routing:** mean F1 1.00, exact answers 41 of 42, 0.00 invented items per answer.
- **Q5 cross-repo, a4-semanta-skills:** mean F1 1.00, exact answers 40 of 40, 0.00 invented items per answer.
- **Q5, routing block over grep:** +1.00 F1 (95% interval +0.99 to +1.00, 21 model-task units): a difference.
- **Q5, skills and routing over grep:** +1.00 F1 (95% interval +1.00 to +1.00, 20 model-task units): a difference.
- **Q5, skills over routing alone:** +0.00 F1 (95% interval +0.00 to +0.01, 20 model-task units): no detectable difference.
- **Q3 version pinning, a shell over no shell [runner v1]:** +25 points (95% interval +8 to +43): a difference.
- **Q3 version pinning, Semanta with routing over grep [runner v1]:** +2 points (95% interval -17 to +18): no detectable difference.
- **Q3 version pinning, Semanta with skills over grep [runner v3]:** +25 points (95% interval +5 to +50): a difference.
- **Q2 shared context, fresh checkout, a1-grep:** 0 of 18 sessions applied the earlier decision (0 to 18%).
- **Q2 shared context, fresh checkout, a3-semanta-routing:** 0 of 12 sessions applied the earlier decision (0 to 24%).
- **Q2 shared context, fresh checkout, a4-semanta-skills:** 5 of 12 sessions applied the earlier decision (19 to 68%).
- **Q1 code search:** a1-grep 45 of 48; a2-semanta 68 of 72; a3-semanta-routing 71 of 72; a4-semanta-skills 46 of 48. Grep alone is near the ceiling, so this task set cannot separate the arms.
- **Semanta tool use** (share of Semanta-arm runs that called any Semanta tool): Q5 94%; Q3 33%; Q1 2%.
- **Tool ceiling** (Semanta tools called directly, no agent): mean F1 1.00 over 8 Q5 tasks. An agent shortfall below this is the agent, not the tool.
<!-- FINDINGS:END -->

## Not built

Hidden-test grading (Q3 and Q1 grade by pattern or by answer match), containers, per-run upstream provider, model slots 4 to 7.
