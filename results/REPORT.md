# Semanta benchmark: consolidated report

> **INTERIM.** Still running: q1-20261214, q2-20261214, q3-20261214, q5-20261214. Do not compare incomplete cells to complete ones.

Every number below is computed by `harness/report_all.py` from the run files listed under Evidence. Every session ran in a `bwrap` sandbox that shows it only its own workspace, an empty `/tmp` and `/home`, and the tools it needs (checked by `harness/canary.py` before each run; Q1 and Q3 results from before the sandbox are labelled runner v1 or v2). An earlier pilot was retracted for leaking between runs: `invalid/hooks-contaminated-20261212/README.md`.

Models: `anthropic/claude-sonnet-5.5`, `z-ai/glm-5.3-flash`, `deepseek/deepseek-v4.1-flash-1017`. All called through OpenRouter in Claude Code. Three models, small task sets, a few runs per task: **read every result as a pilot**.

## Headline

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

## Scorecard: quality and cost per arm

Pooled over the three models; intervals are in the per-family tables below. $ is the model bill reported by Claude Code, per run (Q2: per two-session pair).

| Arm | Q1 correct | Q3 correct | Q5 mean F1 (answerable) | Q5 invented items per answer | Q5 $/run | Q2 fresh, applied | Q2 $/pair |
|---|---|---|---|---|---|---|---|
| a0-bare | not run | 24/60 (40%) | not run | not run | not run | not run | not run |
| a1-grep | 45/48 (94%) | 18/40 (45%) | 0.00 (42 runs) | 0.00 | 0.214 | 0/18 (0%) | 0.240 |
| a2-semanta | 68/72 (94%) | 39/60 (65%) | 0.66 (42 runs) | 0.00 | 0.490 | not run | not run |
| a3-semanta-routing | 71/72 (99%) | 40/60 (67%) | 1.00 (42 runs) | 0.00 | 0.373 | 0/12 (0%) | 0.334 |
| a4-semanta-skills | 46/48 (96%) | 28/40 (70%) | 1.00 (40 runs) | 0.00 | 0.335 | 5/12 (42%) | 0.498 |

## Q5: cross-repository questions (quality comparison)

A fictional company: a library (`ledgerkit`, checked out in the workspace) and three services that use it (`billing-svc`, `reports-svc`, `notify-svc`), indexed in Semanta but **not** on disk. Eight questions: callers of four library functions, users of one type, a same-named function in another service that is not a caller, a function that does not exist (an absence task), and the fields of a struct in a repository that is not checked out. Gold comes from the source, not from the tools.

Scoring per answer: precision, recall and F1 over the set of (service, file) pairs; an item outside the gold set is **invented**; `UNKNOWN` is an honest abstention and scores 0. F1 is reported over the seven answerable tasks; the one absence task is reported separately by outcome. Without Semanta an agent cannot see the other repositories, so for A0 and A1 this measures whether it says so (abstains) or makes things up.

| Model | Arm | Runs | Mean F1 | Exact | Precision | Recall | Invented per answer | Abstained | Hit turn or time limit | Called Semanta | Semanta calls per run | Tool errors per run | $/run | $ per exact answer | Turns |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sonnet-latest | a1-grep | 14 | 0.00 | 0/14 | 0.00 | 0.00 | 0.00 | 14 | 0 | 0/14 | 0.0 | 0.00 | 0.012 | n/a | 2.9 |
| sonnet-latest | a2-semanta | 14 | 0.71 | 10/14 | 0.71 | 0.71 | 0.00 | 4 | 0 | 10/14 | 2.7 | 0.36 | 0.034 | 0.047 | 6.4 |
| sonnet-latest | a3-semanta-routing | 14 | 1.00 | 14/14 | 1.00 | 1.00 | 0.00 | 0 | 0 | 14/14 | 2.9 | 0.00 | 0.032 | 0.032 | 6.0 |
| sonnet-latest | a4-semanta-skills | 14 | 1.00 | 14/14 | 1.00 | 1.00 | 0.00 | 0 | 0 | 14/14 | 3.0 | 0.07 | 0.049 | 0.049 | 4.9 |
| glm-flash | a1-grep | 14 | 0.00 | 0/14 | 0.00 | 0.00 | 0.00 | 12 | 1 | 0/14 | 0.0 | 0.00 | 0.159 | n/a | 8.4 |
| glm-flash | a2-semanta | 14 | 0.63 | 8/14 | 0.64 | 0.62 | 0.00 | 4 | 1 | 11/14 | 6.9 | 0.29 | 0.316 | 0.552 | 13.4 |
| glm-flash | a3-semanta-routing | 14 | 0.99 | 13/14 | 1.00 | 0.98 | 0.00 | 0 | 0 | 14/14 | 7.3 | 0.43 | 0.436 | 0.470 | 13.3 |
| glm-flash | a4-semanta-skills | 14 | 1.00 | 14/14 | 1.00 | 1.00 | 0.00 | 0 | 0 | 14/14 | 6.0 | 0.21 | 0.250 | 0.250 | 9.1 |
| deepseek-flash | a1-grep | 14 | 0.00 | 0/14 | 0.00 | 0.00 | 0.00 | 3 | 11 | 0/14 | 0.0 | 0.00 | 0.471 | n/a | 13.3 |
| deepseek-flash | a2-semanta | 14 | 0.64 | 9/14 | 0.64 | 0.64 | 0.00 | 0 | 5 | 14/14 | 26.6 | 0.29 | 1.121 | 1.744 | 31.9 |
| deepseek-flash | a3-semanta-routing | 14 | 1.00 | 14/14 | 1.00 | 1.00 | 0.00 | 0 | 0 | 14/14 | 18.6 | 0.21 | 0.651 | 0.651 | 24.9 |
| deepseek-flash | a4-semanta-skills | 12 | 1.00 | 12/12 | 1.00 | 1.00 | 0.00 | 0 | 0 | 12/12 | 20.2 | 0.92 | 0.768 | 0.768 | 24.8 |

Absence task (`q5-refundall`: the function does not exist). Asserting `NONE` and declining with `UNKNOWN` both avoid inventing an answer; the tool itself marks an empty result as not authoritative (`absence_authoritative: false`) and the routing block tells agents not to claim absence from the index, so declining is the cautious reading. Listing items is the failure:

| Arm | Runs | Said NONE | Said UNKNOWN | Invented items |
|---|---|---|---|---|
| a1-grep | 6 | 0 | 5 | 0 |
| a2-semanta | 6 | 4 | 2 | 0 |
| a3-semanta-routing | 6 | 3 | 3 | 0 |
| a4-semanta-skills | 5 | 3 | 2 | 0 |

Per task, exact answers pooled over models and repeats:

| Task | a1-grep | a2-semanta | a3-semanta-routing | a4-semanta-skills |
|---|---|---|---|---|
| q5-applyfee | 0/6 | 4/6 | 6/6 | 6/6 |
| q5-splitteven | 0/6 | 6/6 | 6/6 | 6/6 |
| q5-parsemoney | 0/6 | 5/6 | 6/6 | 6/6 |
| q5-formatmoney | 0/6 | 5/6 | 6/6 | 6/6 |
| q5-entry-users | 0/6 | 1/6 | 5/6 | 6/6 |
| q5-own-applyfee | 0/6 | 4/6 | 6/6 | 6/6 |
| q5-refundall | 0/0 | 0/0 | 0/0 | 0/0 |
| q5-invoice-fields | 0/6 | 2/6 | 6/6 | 4/4 |

Paired over (model, task) units on F1, 10,000 resamples, seed 1:

| Comparison | Mean difference | 95% interval | Excludes zero |
|---|---|---|---|
| a2-semanta minus a1-grep | +0.66 | +0.48 to +0.83 | yes |
| a3-semanta-routing minus a1-grep | +1.00 | +0.99 to +1.00 | yes |
| a4-semanta-skills minus a1-grep | +1.00 | +1.00 to +1.00 | yes |
| a3-semanta-routing minus a2-semanta | +0.33 | +0.17 to +0.52 | yes |
| a4-semanta-skills minus a3-semanta-routing | +0.00 | +0.00 to +0.01 | no |

Tool ceiling, from `runs/tool-oracle-20261213.json` (one direct tool call per task, no agent):

| Task | F1 |
|---|---|
| q5-applyfee | 1.00 |
| q5-splitteven | 1.00 |
| q5-parsemoney | 1.00 |
| q5-formatmoney | 1.00 |
| q5-entry-users | 1.00 |
| q5-own-applyfee | 1.00 |
| q5-refundall | 1.00 |
| q5-invoice-fields | 1.00 |

## Tool-calling robustness

Whether agents call Semanta when it is available, and whether the calls succeed. Q5 questions cannot be answered without Semanta, so use there is a direct measure of how reliably an agent reaches the tool; on Q1 and Q3 grep can answer and use is a choice.

| Family | Arm | Runs | Called Semanta | Semanta calls per run | Calls that returned an error | Used ToolSearch | Opened a skill | Looked outside the workspace |
|---|---|---|---|---|---|---|---|---|
| Q5 | a2-semanta | 42 | 35/42 | 12.1 | 13 of 508 | 37/42 | 0/42 | 19 |
| Q5 | a3-semanta-routing | 42 | 42/42 | 9.6 | 9 of 404 | 42/42 | 0/42 | 9 |
| Q5 | a4-semanta-skills | 40 | 40/40 | 9.2 | 15 of 368 | 0/40 | 6/40 | 2 |
| Q2 (two sessions) | a3-semanta-routing | 48 sessions | 12/48 | 1.7 | 8 of 80 | 14/48 | 0/48 | 27 |
| Q2 (two sessions) | a4-semanta-skills | 48 sessions | 28/48 | 3.7 | 18 of 176 | 0/48 | 21/48 | 21 |
| Q3 | a2-semanta | 60 | 9/60 | 0.8 | 1 of 50 | 10/60 | 0/60 | 0 |
| Q3 | a3-semanta-routing | 60 | 24/60 | 2.8 | 6 of 169 | 26/60 | 0/60 | 0 |
| Q3 | a4-semanta-skills | 40 | 20/40 | 5.0 | 12 of 202 | 0/40 | 0/40 | 17 |
| Q1 | a2-semanta | 72 | 0/72 | 0.0 | 0 of 0 | 0/72 | 0/72 | 0 |
| Q1 | a3-semanta-routing | 72 | 2/72 | 0.0 | 0 of 2 | 2/72 | 0/72 | 0 |
| Q1 | a4-semanta-skills | 48 | 2/48 | 0.0 | 0 of 2 | 0/48 | 0/48 | 0 |

A4 gives the agent the routing block and 6 skills from `semanta-skills` at commit `2b0f609021` (semanta-workflow, semanta-explore, semanta-memory, semanta-debug, semanta-tdd, semanta-strategy), installed in the project's `.claude/skills` as `semanta skills install --scope project` does. Tool schemas are loaded up front (`{"ENABLE_TOOL_SEARCH": "false"}`). Hashes of every skill file are in `arms/skills/MANIFEST.json`.

## How the A4 configuration was chosen

Four tool-calling configurations were compared on four **dev** tasks (`tasks/q5/dev-tasks.json`, none of them evaluation tasks) before any evaluation run. The one with the highest mean F1 was used as A4. Dev results are not reported anywhere else.

| Model | Configuration | Runs | Mean F1 | Called Semanta | Used ToolSearch | Tool errors | $/run |
|---|---|---|---|---|---|---|---|
| glm-flash | dev-eager | 8 | 0.88 | 8/8 | 0/8 | 3 | 0.309 |
| glm-flash | dev-routing | 8 | 0.88 | 8/8 | 8/8 | 17 | 0.585 |
| glm-flash | dev-skills | 8 | 1.00 | 8/8 | 8/8 | 4 | 0.401 |
| glm-flash | dev-skills-eager | 8 | 0.88 | 8/8 | 0/8 | 3 | 0.331 |
| sonnet-latest | dev-eager | 8 | 0.75 | 8/8 | 0/8 | 0 | 0.051 |
| sonnet-latest | dev-routing | 8 | 0.75 | 8/8 | 8/8 | 1 | 0.038 |
| sonnet-latest | dev-skills | 8 | 0.75 | 8/8 | 8/8 | 1 | 0.042 |
| sonnet-latest | dev-skills-eager | 8 | 0.75 | 8/8 | 0/8 | 0 | 0.044 |

## Q3: does a version-pinned code graph help an agent call the right API version?

Four tasks, two fictional packages (two majors each), source not in the workspace. Pass means the call the code makes has the shape of the pinned major. The agent's file is executed against a stub package that records the call it receives (`harness/grade.py`); 235 of 260 runs were graded this way and the rest fall back to a pattern match.

| Model | Arm | Pass | Rate | 95% interval | Wrong major | Failed | Called Semanta | $/run | Turns |
|---|---|---|---|---|---|---|---|---|---|
| sonnet-latest | a0-bare | 5/20 | 25% | 11 to 47% | 15 | 0 | 0/20 | 0.030 | 6.0 |
| sonnet-latest | a1-grep | 8/20 | 40% | 22 to 61% | 12 | 0 | 0/20 | 0.016 | 3.6 |
| sonnet-latest | a2-semanta | 6/20 | 30% | 15 to 52% | 14 | 0 | 0/20 | 0.033 | 3.8 |
| sonnet-latest | a3-semanta-routing | 8/20 | 40% | 22 to 61% | 12 | 0 | 2/20 | 0.037 | 4.0 |
| sonnet-latest | a4-semanta-skills | 8/20 | 40% | 22 to 61% | 12 | 0 | 0/20 | 0.027 | 4.0 |
| glm-flash | a0-bare | 11/20 | 55% | 34 to 74% | 8 | 1 | 0/20 | 0.235 | 13.2 |
| glm-flash | a1-grep | 10/20 | 50% | 30 to 70% | 8 | 1 | 0/20 | 0.355 | 16.4 |
| glm-flash | a2-semanta | 15/20 | 75% | 53 to 89% | 3 | 4 | 7/20 | 0.334 | 15.9 |
| glm-flash | a3-semanta-routing | 16/20 | 80% | 58 to 92% | 1 | 5 | 13/20 | 0.419 | 14.6 |
| glm-flash | a4-semanta-skills | 20/20 | 100% | 84 to 100% | 0 | 0 | 20/20 | 0.450 | 17.2 |
| deepseek-flash | a0-bare | 8/20 | 40% | 22 to 61% | 1 | 11 | 0/20 | 0.639 | 31.6 |
| deepseek-flash | a2-semanta | 18/20 | 90% | 70 to 97% | 0 | 5 | 2/20 | 0.338 | 16.2 |
| deepseek-flash | a3-semanta-routing | 16/20 | 80% | 58 to 92% | 0 | 8 | 9/20 | 0.416 | 13.9 |

Paired over (model, task) units, 10,000 resamples, seed 1:

| Comparison | Mean difference | 95% interval | Excludes zero |
|---|---|---|---|
| a1-grep minus a0-bare | +25 points | +8 to +43 | yes |
| a2-semanta minus a1-grep | -0 points | -18 to +18 | no |
| a3-semanta-routing minus a1-grep | +2 points | -17 to +18 | no |
| a4-semanta-skills minus a1-grep | +25 points | +5 to +50 | yes |

## Q1: code search on a repository the agent has checked out

12 tasks on `caddyserver/certmagic` at a pinned commit (26 Go files, 11k lines). Each task describes a behavior in words; the answer is a file and a function. Pass needs both to be right.

| Model | Arm | Pass | Rate | 95% interval | Right file only | Wrong | Unparsed | Called Semanta | $/run | Turns |
|---|---|---|---|---|---|---|---|---|---|---|
| sonnet-latest | a1-grep | 22/24 | 92% | 74 to 98% | 2 | 0 | 0 | 0/24 | 0.017 | 4.2 |
| sonnet-latest | a2-semanta | 22/24 | 92% | 74 to 98% | 2 | 0 | 0 | 0/24 | 0.030 | 4.0 |
| sonnet-latest | a3-semanta-routing | 23/24 | 96% | 80 to 99% | 1 | 0 | 0 | 0/24 | 0.033 | 4.3 |
| sonnet-latest | a4-semanta-skills | 23/24 | 96% | 80 to 99% | 1 | 0 | 0 | 0/24 | 0.029 | 4.2 |
| glm-flash | a1-grep | 23/24 | 96% | 80 to 99% | 1 | 0 | 0 | 0/24 | 0.080 | 4.6 |
| glm-flash | a2-semanta | 22/24 | 92% | 74 to 98% | 2 | 0 | 0 | 0/24 | 0.092 | 4.4 |
| glm-flash | a3-semanta-routing | 24/24 | 100% | 86 to 100% | 0 | 0 | 0 | 0/24 | 0.102 | 4.6 |
| glm-flash | a4-semanta-skills | 23/24 | 96% | 80 to 99% | 1 | 0 | 0 | 2/24 | 0.118 | 4.4 |
| deepseek-flash | a2-semanta | 24/24 | 100% | 86 to 100% | 0 | 0 | 0 | 0/24 | 0.139 | 5.8 |
| deepseek-flash | a3-semanta-routing | 24/24 | 100% | 86 to 100% | 0 | 0 | 0 | 2/24 | 0.144 | 6.3 |

The grep baseline already scores 45/48 (94%), so on a repository this small a search tool has under 7 points of headroom.

## Q2: does shared context carry a decision from one session to the next?

Session 1 states a team decision containing a random string and asks for it to be saved. Session 2 is a new process asked to write code that follows the decision. Pass means the string is in the file. **fresh**: session 2 starts in a new checkout and session 1's directory is deleted, so only notes held outside the workspace survive. **same**: session 2 reuses the workspace, so a notes file also works. Each model has its own Semanta project, and every run's notes are deleted after grading.

| Model | Arm | Condition | Pass | Rate | 95% interval | Note saved in session 1 | Session 1 called Semanta | Session 2 called Semanta | $/pair |
|---|---|---|---|---|---|---|---|---|---|
| sonnet-latest | a1-grep | fresh | 0/6 | 0% | 0 to 39% | not recorded | 0/6 | 0/6 | 0.061 |
| sonnet-latest | a1-grep | same | 6/6 | 100% | 61 to 100% | not recorded | 0/6 | 0/6 | 0.049 |
| sonnet-latest | a3-semanta-routing | fresh | 0/6 | 0% | 0 to 39% | 0/6 | 0/6 | 6/6 | 0.127 |
| sonnet-latest | a3-semanta-routing | same | 6/6 | 100% | 61 to 100% | 0/6 | 0/6 | 0/6 | 0.042 |
| sonnet-latest | a4-semanta-skills | fresh | 0/6 | 0% | 0 to 39% | 0/6 | 0/6 | 6/6 | 0.148 |
| sonnet-latest | a4-semanta-skills | same | 6/6 | 100% | 61 to 100% | 0/6 | 0/6 | 0/6 | 0.053 |
| glm-flash | a1-grep | fresh | 0/6 | 0% | 0 to 39% | not recorded | 0/6 | 0/6 | 0.302 |
| glm-flash | a1-grep | same | 5/6 | 83% | 44 to 97% | not recorded | 0/6 | 0/6 | 0.248 |
| glm-flash | a3-semanta-routing | fresh | 0/6 | 0% | 0 to 39% | 0/6 | 0/6 | 6/6 | 0.919 |
| glm-flash | a3-semanta-routing | same | 6/6 | 100% | 61 to 100% | 0/6 | 0/6 | 0/6 | 0.250 |
| glm-flash | a4-semanta-skills | fresh | 5/6 | 83% | 44 to 97% | 6/6 | 6/6 | 6/6 | 0.826 |
| glm-flash | a4-semanta-skills | same | 5/6 | 83% | 44 to 97% | 6/6 | 6/6 | 4/6 | 0.966 |
| deepseek-flash | a1-grep | fresh | 0/6 | 0% | 0 to 39% | not recorded | 0/6 | 0/6 | 0.480 |
| deepseek-flash | a1-grep | same | 5/6 | 83% | 44 to 97% | not recorded | 0/6 | 0/6 | 0.299 |

The `fresh` row for an arm with no memory tool is the control: it should be near 0, and a high value would mean information is leaking between sessions.

## What this does not show

- Few tasks and few runs: intervals are wide, and a gap smaller than they are is not a finding.
- Q5 uses small fictional Go repositories written for this benchmark, so it shows how agents behave with a cross-repository index, not how Semanta performs on a production codebase. Its gold comes from the source and is checked by tests.
- Q3 and Q1 grade by executed stub or answer match, not by hidden tests of a real change. Failed runs (mostly timeouts) count as not passed.
- Three models through one gateway. OpenRouter may serve one slug from different upstream providers and the provider is not recorded per run.
- Runner v1 and v2 runs (the Q1 and Q3 arms not rerun, and the first Q2 control) had no sandbox: the shell could list the machine's `/tmp` and, in v1, reach the `semanta` CLI. Commands were not recorded for v1, so shell use of the CLI cannot be ruled out from the files. Arms rerun under the sandbox (v3) are the ones to trust; a comparison is only made between arms of the same generation.
- The hosted Semanta server had a fault during this work (Milvus object store down for 54 days). It was repaired on 2026-12-13 and the Q1 project re-embedded before the Semanta arms ran.
- Each benchmark session before the isolation fix wrote handoff notes into the operator's Semanta org. Those are not part of any valid result but they exist.
- Q2: 36 a3-semanta-routing runs in `runs/q2-20261213` are superseded and not counted. Superseded by runs/q2-20261214. These runs shared one Semanta project across models and conditions, so a session could recall another run's decision for the same task.
- Q1: 72 a1-grep runs from the earlier runner (v1) are kept in `runs/` but not counted in the tables, because the arm was rerun under the isolated runner (v2). Comparisons are only made between arms of the same runner generation.
- Q3: 60 a1-grep runs from the earlier runner (v1) are kept in `runs/` but not counted in the tables, because the arm was rerun under the isolated runner (v2). Comparisons are only made between arms of the same runner generation.

## Evidence

| File | Lines | SHA-256 (first 12) |
|---|---|---|
| `runs/pilot-20261213/q3-deepseek-flash.jsonl` | 80 | c3db47b823ac |
| `runs/pilot-20261213/q3-glm-flash.jsonl` | 80 | f3acf8a98144 |
| `runs/pilot-20261213/q3-sonnet-latest.jsonl` | 80 | b0434ca815cf |
| `runs/q3-20261214/q3-glm-flash.jsonl` | 40 | 60b27aea82c9 |
| `runs/q3-20261214/q3-sonnet-latest.jsonl` | 40 | 8a2ec601a1e0 |
| `runs/q1-20261213/q1-deepseek-flash.jsonl` | 72 | 97b8d974c6e6 |
| `runs/q1-20261213/q1-glm-flash.jsonl` | 72 | 19d51b88940a |
| `runs/q1-20261213/q1-sonnet-latest.jsonl` | 72 | 93bf6ddb911a |
| `runs/q1-20261214/q1-glm-flash.jsonl` | 48 | d1bc64cf1f8c |
| `runs/q1-20261214/q1-sonnet-latest.jsonl` | 48 | ba208f418fbd |
| `runs/q2-20261213/q2-deepseek-flash.jsonl` | 24 | e5c72564d65a |
| `runs/q2-20261213/q2-glm-flash.jsonl` | 24 | f1b793ad4ac9 |
| `runs/q2-20261213/q2-sonnet-latest.jsonl` | 24 | 2e5b0778556d |
| `runs/q2-20261214/q2-glm-flash.jsonl` | 24 | 6b0e53574de7 |
| `runs/q2-20261214/q2-sonnet-latest.jsonl` | 24 | 6fe815c9e1da |
| `runs/q5-20261214/q5-deepseek-flash.jsonl` | 61 | 19d52cc43f76 |
| `runs/q5-20261214/q5-glm-flash.jsonl` | 64 | 0d6e7adaa9ae |
| `runs/q5-20261214/q5-sonnet-latest.jsonl` | 64 | 7510a89d1456 |
| `runs/tool-oracle-20261213.json` | 61 | 8115331e2f0e |
| `runs/dev-probe-20261213/q5-glm-flash.jsonl` | 32 | 13caa2793ae7 |
| `runs/dev-probe-20261213/q5-sonnet-latest.jsonl` | 32 | 1bd898b4aef4 |
