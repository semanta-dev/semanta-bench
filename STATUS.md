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

## Findings (numbers and intervals are in `results/REPORT.md`, computed from the runs)

1. Q3: a shell helps (+25 points over no shell, interval +8 to +43). Semanta over grep shows no detectable difference (0 points, interval -18 to +18), with or without the routing block. 33 of 120 Semanta-arm runs called a Semanta tool at all. The +13 lead in the retracted pilot did not reproduce.
2. Q2: with no memory tool and a fresh checkout, 0 of 18 sessions applied the earlier decision (control holds). With Semanta notes and the routing block, 10 of 18 did. By model: DeepSeek 6 of 6, GLM 4 of 6, Sonnet 0 of 6 (Sonnet recalled every time but never saved a note).
3. Q1: grep 68 of 72, Semanta 68 of 72, Semanta with routing 71 of 72. Only 2 of 144 Semanta-arm runs called a Semanta tool, because the agents already find the answer with grep on a repository this small. The task set cannot separate the arms.

## Added 2026-12-14

| Piece | Where |
|---|---|
| A4 arm: six `semanta-skills` skills (hashed) plus routing block plus eager tool schemas | `arms/a4-semanta-skills.json`, `arms/skills/` |
| Q5 cross-repo family: four fictional Go repositories, 8 tasks, 4 dev tasks | `tasks/q5/` |
| Quality scorer: precision, recall, F1, invented items, abstention | `harness/grade.py` (`score_q5`) |
| Direct-tool ceiling for Q5 | `harness/tool_oracle.py`, `runs/tool-oracle-20261213.json` |
| Dev probe that chose A4's configuration on dev tasks | `harness/dev_probe.sh`, `runs/dev-probe-20261213/` |
| Sandbox: each session runs in `bwrap` and sees only its workspace; checked by the canary and by tests | `harness/run.py` (`sandbox_prefix`), `harness/canary.py`, `tests/test_bench.py` (`Sandbox`) |
| Q2 with one Semanta project per model and notes deleted after each run | `harness/run_q2.py` |
| Evaluation script | `harness/full.sh` |

## Not built

Hidden-test grading (Q3 and Q1 grade by pattern or by answer match), containers, per-run upstream provider, model slots 4 to 7.
