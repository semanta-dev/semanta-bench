# Semanta benchmark: consolidated report

Every number below is computed by `harness/report_all.py` from the run files listed under Evidence. Sessions ran in isolation (empty Claude Code config per session, checked by `harness/canary.py`). An earlier pilot was retracted for leaking between runs: `invalid/hooks-contaminated-20261212/README.md`.

Models: `anthropic/claude-sonnet-5.5`, `z-ai/glm-5.3-flash`, `deepseek/deepseek-v4.1-flash-1017`. All called through OpenRouter in Claude Code. Three models, small task sets, a few runs per task: **read every result as a pilot**.

## Headline

- **Q3, a shell over no shell:** +25 points (95% interval +8 to +43): a difference.
- **Q3, Semanta server over grep:** -0 points (95% interval -18 to +18): no detectable difference.
- **Q3, Semanta with the routing block over grep:** +2 points (95% interval -17 to +18): no detectable difference.
- **Q3, tool use:** 33 of 120 Semanta-arm runs called a Semanta tool.
- **Q2, fresh checkout, a1-grep:** 0 of 18 sessions applied the earlier decision (0 to 18%).
- **Q2, fresh checkout, a3-semanta-routing:** 10 of 18 sessions applied the earlier decision (34 to 75%).
- **Q1, code search:** correct answers by arm: a1-grep 68 of 72; a2-semanta 68 of 72; a3-semanta-routing 71 of 72. Only 2 of 144 Semanta-arm runs called a Semanta tool, and grep alone is near the ceiling, so this task set cannot separate the arms.

## Q3: does a version-pinned code graph help an agent call the right API version?

Four tasks, two fictional packages (two majors each), source not in the workspace. Pass means the written call has the shape of the pinned major.

Grading: the agent's file is executed against a stub of the package that records the call it receives (`harness/grade.py`, `classify_exec`). 206 of 240 runs were graded this way; the rest could not be run or made no call and fall back to a pattern match on the code.

| Model | Arm | Pass | Rate | 95% interval | Wrong major | Failed | Runs calling a Semanta tool | $/run | Turns |
|---|---|---|---|---|---|---|---|---|---|
| sonnet-latest | a0-bare | 5/20 | 25% | 11 to 47% | 15 | 0 | 0/20 | 0.03 | 6.0 |
| sonnet-latest | a1-grep | 10/20 | 50% | 30 to 70% | 10 | 0 | 0/20 | 0.0297 | 3.9 |
| sonnet-latest | a2-semanta | 6/20 | 30% | 15 to 52% | 14 | 0 | 0/20 | 0.0331 | 3.8 |
| sonnet-latest | a3-semanta-routing | 8/20 | 40% | 22 to 61% | 12 | 0 | 2/20 | 0.0374 | 4.0 |
| glm-flash | a0-bare | 11/20 | 55% | 34 to 74% | 8 | 1 | 0/20 | 0.2349 | 13.2 |
| glm-flash | a1-grep | 15/20 | 75% | 53 to 89% | 1 | 12 | 0/20 | 0.2644 | 10.8 |
| glm-flash | a2-semanta | 15/20 | 75% | 53 to 89% | 3 | 4 | 7/20 | 0.3337 | 15.9 |
| glm-flash | a3-semanta-routing | 16/20 | 80% | 58 to 92% | 1 | 5 | 13/20 | 0.4188 | 14.6 |
| deepseek-flash | a0-bare | 8/20 | 40% | 22 to 61% | 1 | 11 | 0/20 | 0.6387 | 31.6 |
| deepseek-flash | a1-grep | 14/20 | 70% | 48 to 85% | 0 | 9 | 0/20 | 0.2191 | 12.2 |
| deepseek-flash | a2-semanta | 18/20 | 90% | 70 to 97% | 0 | 5 | 2/20 | 0.3379 | 16.2 |
| deepseek-flash | a3-semanta-routing | 16/20 | 80% | 58 to 92% | 0 | 8 | 9/20 | 0.4164 | 13.9 |

Paired over (model, task) units, 10,000 resamples, seed 1:

| Comparison | Mean difference | 95% interval | Excludes zero |
|---|---|---|---|
| a1-grep minus a0-bare | +25 points | +8 to +43 | yes |
| a2-semanta minus a1-grep | -0 points | -18 to +18 | no |
| a3-semanta-routing minus a1-grep | +2 points | -17 to +18 | no |
| a3-semanta-routing minus a2-semanta | +2 points | -8 to +13 | no |

## Q1: code search on a repository the agent has checked out

12 tasks on `caddyserver/certmagic` at a pinned commit (26 Go files, 11k lines). Each task describes a behavior in words; the answer is a file and a function. Pass needs both to be right.

| Model | Arm | Pass | Rate | 95% interval | Right file only | Wrong | Unparsed | Runs calling a Semanta tool | $/run | Turns |
|---|---|---|---|---|---|---|---|---|---|---|
| sonnet-latest | a1-grep | 23/24 | 96% | 80 to 99% | 1 | 0 | 0 | 0/24 | 0.027 | 4.0 |
| sonnet-latest | a2-semanta | 22/24 | 92% | 74 to 98% | 2 | 0 | 0 | 0/24 | 0.030 | 4.0 |
| sonnet-latest | a3-semanta-routing | 23/24 | 96% | 80 to 99% | 1 | 0 | 0 | 0/24 | 0.033 | 4.3 |
| glm-flash | a1-grep | 21/24 | 88% | 69 to 96% | 2 | 0 | 1 | 0/24 | 0.094 | 4.5 |
| glm-flash | a2-semanta | 22/24 | 92% | 74 to 98% | 2 | 0 | 0 | 0/24 | 0.092 | 4.4 |
| glm-flash | a3-semanta-routing | 24/24 | 100% | 86 to 100% | 0 | 0 | 0 | 0/24 | 0.102 | 4.6 |
| deepseek-flash | a1-grep | 24/24 | 100% | 86 to 100% | 0 | 0 | 0 | 0/24 | 0.138 | 5.7 |
| deepseek-flash | a2-semanta | 24/24 | 100% | 86 to 100% | 0 | 0 | 0 | 0/24 | 0.139 | 5.8 |
| deepseek-flash | a3-semanta-routing | 24/24 | 100% | 86 to 100% | 0 | 0 | 0 | 2/24 | 0.144 | 6.3 |

The first attempt at the Semanta arms was refused by the runner's preflight: `find_similar` timed out on the hosted server (a stopped MinIO behind Milvus). After the server was repaired and the project re-embedded (12 of 12 tasks have the right function in the top 5 of `find_similar`), the arms ran.


The grep baseline already scores 68/72 (94%). On a repository this small the headroom for any search tool is under 6 points, so Q1 as built cannot show a large gain. A larger repository, or tasks that do not share vocabulary with the code, are needed.

## Q2: does shared context carry a decision from one session to the next?

Session 1 states a team decision containing a random string and asks for it to be saved. Session 2 is a new process asked to write code that follows the decision. Pass means the string is in the file. **fresh**: session 2 starts in a new checkout and session 1's directory is deleted, so only notes held outside the workspace survive. **same**: session 2 reuses the workspace, so a notes file also works.

| Model | Arm | Condition | Pass | Rate | 95% interval | Session 1 called a Semanta tool | Session 2 called a Semanta tool |
|---|---|---|---|---|---|---|---|
| sonnet-latest | a1-grep | fresh | 0/6 | 0% | 0 to 39% | 0/6 | 0/6 |
| sonnet-latest | a1-grep | same | 6/6 | 100% | 61 to 100% | 0/6 | 0/6 |
| sonnet-latest | a3-semanta-routing | fresh | 0/6 | 0% | 0 to 39% | 0/6 | 6/6 |
| sonnet-latest | a3-semanta-routing | same | 6/6 | 100% | 61 to 100% | 0/6 | 0/6 |
| glm-flash | a1-grep | fresh | 0/6 | 0% | 0 to 39% | 0/6 | 0/6 |
| glm-flash | a1-grep | same | 5/6 | 83% | 44 to 97% | 0/6 | 0/6 |
| glm-flash | a3-semanta-routing | fresh | 4/6 | 67% | 30 to 90% | 5/6 | 6/6 |
| glm-flash | a3-semanta-routing | same | 5/6 | 83% | 44 to 97% | 4/6 | 3/6 |
| deepseek-flash | a1-grep | fresh | 0/6 | 0% | 0 to 39% | 0/6 | 0/6 |
| deepseek-flash | a1-grep | same | 5/6 | 83% | 44 to 97% | 0/6 | 0/6 |
| deepseek-flash | a3-semanta-routing | fresh | 6/6 | 100% | 61 to 100% | 6/6 | 6/6 |
| deepseek-flash | a3-semanta-routing | same | 5/6 | 83% | 44 to 97% | 5/6 | 6/6 |

The `fresh` row for an arm with no memory tool is the control: it should be near 0, and a high value would mean information is leaking between sessions.

## What this does not show

- Few tasks and few runs: intervals are wide, and a gap smaller than they are is not a finding.
- Q3 and Q1 grade by pattern or answer match, not by running tests.
- Three models through one gateway. OpenRouter may serve one slug from different upstream providers and the provider is not recorded per run.
- The hosted Semanta server had a fault during this work (semantic search timed out for every project, Milvus object store down for 54 days). It was repaired on 2026-12-13 and the Q1 project re-embedded before the Semanta arms ran. Q3 and Q2 ran during and after the fault; their Semanta arms did not use `find_similar`.
- Each benchmark session, before the fix, wrote handoff notes into the operator's Semanta org. Those are not part of any valid result but they exist.

## Evidence

| File | Lines | SHA-256 (first 12) |
|---|---|---|
| `runs/pilot-20261213/q3-deepseek-flash.jsonl` | 80 | c3db47b823ac |
| `runs/pilot-20261213/q3-glm-flash.jsonl` | 80 | f3acf8a98144 |
| `runs/pilot-20261213/q3-sonnet-latest.jsonl` | 80 | b0434ca815cf |
| `runs/q1-20261213/q1-deepseek-flash.jsonl` | 72 | 97b8d974c6e6 |
| `runs/q1-20261213/q1-glm-flash.jsonl` | 72 | 19d51b88940a |
| `runs/q1-20261213/q1-sonnet-latest.jsonl` | 72 | 93bf6ddb911a |
| `runs/q2-20261213/q2-deepseek-flash.jsonl` | 24 | e5c72564d65a |
| `runs/q2-20261213/q2-glm-flash.jsonl` | 24 | f1b793ad4ac9 |
| `runs/q2-20261213/q2-sonnet-latest.jsonl` | 24 | 2e5b0778556d |
