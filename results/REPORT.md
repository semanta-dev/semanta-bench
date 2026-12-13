# Semanta benchmark: consolidated report

Every number below is computed by `harness/report_all.py` from the run files listed under Evidence. Every session ran in a `bwrap` sandbox that shows it only its own workspace, an empty `/tmp` and `/home`, and the tools it needs (checked by `harness/canary.py` before each run; Q1 and Q3 results from before the sandbox are labelled runner v1 or v2). An earlier pilot was retracted for leaking between runs: `invalid/hooks-contaminated-20261212/README.md`.

Models: `anthropic/claude-sonnet-5.5`, `z-ai/glm-5.3-flash`, `deepseek/deepseek-v4.1-flash-1017`. All called through OpenRouter in Claude Code. Three models, small task sets, a few runs per task: **read every result as a pilot**.

## Headline

- **Q3 version pinning, a shell over no shell:** +25 points (95% interval +8 to +43): a difference.
- **Q3 version pinning, Semanta with routing over grep:** +2 points (95% interval -17 to +18): no detectable difference.
- **Q2 shared context, fresh checkout, a1-grep:** 0 of 18 sessions applied the earlier decision (0 to 18%).
- **Q1 code search:** a1-grep 68 of 72; a2-semanta 68 of 72; a3-semanta-routing 71 of 72. Grep alone is near the ceiling, so this task set cannot separate the arms.
- **Semanta tool use** (share of Semanta-arm runs that called any Semanta tool): Q3 28%; Q1 1%.
- **Tool ceiling** (Semanta tools called directly, no agent): mean F1 1.00 over 8 Q5 tasks. An agent shortfall below this is the agent, not the tool.

## Scorecard: quality and cost per arm

Pooled over the three models; intervals are in the per-family tables below. $ is the model bill reported by Claude Code, per run (Q2: per two-session pair).

| Arm | Q1 correct | Q3 correct | Q5 mean F1 (answerable) | Q5 invented items per answer | Q5 $/run | Q2 fresh, applied | Q2 $/pair |
|---|---|---|---|---|---|---|---|
| a0-bare | not run | 24/60 (40%) | not run | not run | not run | not run | not run |
| a1-grep | 68/72 (94%) | 39/60 (65%) | not run | not run | not run | 0/18 (0%) | 0.240 |
| a2-semanta | 68/72 (94%) | 39/60 (65%) | not run | not run | not run | not run | not run |
| a3-semanta-routing | 71/72 (99%) | 40/60 (67%) | not run | not run | not run | not run | not run |
| a4-semanta-skills | not run | not run | not run | not run | not run | not run | not run |

## Tool-calling robustness

Whether agents call Semanta when it is available, and whether the calls succeed. Q5 questions cannot be answered without Semanta, so use there is a direct measure of how reliably an agent reaches the tool; on Q1 and Q3 grep can answer and use is a choice.

| Family | Arm | Runs | Called Semanta | Semanta calls per run | Calls that returned an error | Used ToolSearch | Opened a skill | Escaped the workspace |
|---|---|---|---|---|---|---|---|---|
| Q3 | a2-semanta | 60 | 9/60 | 0.8 | 1 of 50 | 10/60 | 0/60 | 0 |
| Q3 | a3-semanta-routing | 60 | 24/60 | 2.8 | 6 of 169 | 26/60 | 0/60 | 0 |
| Q1 | a2-semanta | 72 | 0/72 | 0.0 | 0 of 0 | 0/72 | 0/72 | 0 |
| Q1 | a3-semanta-routing | 72 | 2/72 | 0.0 | 0 of 2 | 2/72 | 0/72 | 0 |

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

Four tasks, two fictional packages (two majors each), source not in the workspace. Pass means the call the code makes has the shape of the pinned major. The agent's file is executed against a stub package that records the call it receives (`harness/grade.py`); 206 of 240 runs were graded this way and the rest fall back to a pattern match.

| Model | Arm | Pass | Rate | 95% interval | Wrong major | Failed | Called Semanta | $/run | Turns |
|---|---|---|---|---|---|---|---|---|---|
| sonnet-latest | a0-bare | 5/20 | 25% | 11 to 47% | 15 | 0 | 0/20 | 0.030 | 6.0 |
| sonnet-latest | a1-grep | 10/20 | 50% | 30 to 70% | 10 | 0 | 0/20 | 0.030 | 3.9 |
| sonnet-latest | a2-semanta | 6/20 | 30% | 15 to 52% | 14 | 0 | 0/20 | 0.033 | 3.8 |
| sonnet-latest | a3-semanta-routing | 8/20 | 40% | 22 to 61% | 12 | 0 | 2/20 | 0.037 | 4.0 |
| glm-flash | a0-bare | 11/20 | 55% | 34 to 74% | 8 | 1 | 0/20 | 0.235 | 13.2 |
| glm-flash | a1-grep | 15/20 | 75% | 53 to 89% | 1 | 12 | 0/20 | 0.264 | 10.8 |
| glm-flash | a2-semanta | 15/20 | 75% | 53 to 89% | 3 | 4 | 7/20 | 0.334 | 15.9 |
| glm-flash | a3-semanta-routing | 16/20 | 80% | 58 to 92% | 1 | 5 | 13/20 | 0.419 | 14.6 |
| deepseek-flash | a0-bare | 8/20 | 40% | 22 to 61% | 1 | 11 | 0/20 | 0.639 | 31.6 |
| deepseek-flash | a1-grep | 14/20 | 70% | 48 to 85% | 0 | 9 | 0/20 | 0.219 | 12.2 |
| deepseek-flash | a2-semanta | 18/20 | 90% | 70 to 97% | 0 | 5 | 2/20 | 0.338 | 16.2 |
| deepseek-flash | a3-semanta-routing | 16/20 | 80% | 58 to 92% | 0 | 8 | 9/20 | 0.416 | 13.9 |

Paired over (model, task) units, 10,000 resamples, seed 1:

| Comparison | Mean difference | 95% interval | Excludes zero |
|---|---|---|---|
| a1-grep minus a0-bare | +25 points | +8 to +43 | yes |
| a2-semanta minus a1-grep | -0 points | -18 to +18 | no |
| a3-semanta-routing minus a1-grep | +2 points | -17 to +18 | no |

## Q1: code search on a repository the agent has checked out

12 tasks on `caddyserver/certmagic` at a pinned commit (26 Go files, 11k lines). Each task describes a behavior in words; the answer is a file and a function. Pass needs both to be right.

| Model | Arm | Pass | Rate | 95% interval | Right file only | Wrong | Unparsed | Called Semanta | $/run | Turns |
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

The grep baseline already scores 68/72 (94%), so on a repository this small a search tool has under 6 points of headroom.

## Q2: does shared context carry a decision from one session to the next?

Session 1 states a team decision containing a random string and asks for it to be saved. Session 2 is a new process asked to write code that follows the decision. Pass means the string is in the file. **fresh**: session 2 starts in a new checkout and session 1's directory is deleted, so only notes held outside the workspace survive. **same**: session 2 reuses the workspace, so a notes file also works. Each model has its own Semanta project, and every run's notes are deleted after grading.

| Model | Arm | Condition | Pass | Rate | 95% interval | Note saved in session 1 | Session 1 called Semanta | Session 2 called Semanta | $/pair |
|---|---|---|---|---|---|---|---|---|---|
| sonnet-latest | a1-grep | fresh | 0/6 | 0% | 0 to 39% | not recorded | 0/6 | 0/6 | 0.061 |
| sonnet-latest | a1-grep | same | 6/6 | 100% | 61 to 100% | not recorded | 0/6 | 0/6 | 0.049 |
| glm-flash | a1-grep | fresh | 0/6 | 0% | 0 to 39% | not recorded | 0/6 | 0/6 | 0.302 |
| glm-flash | a1-grep | same | 5/6 | 83% | 44 to 97% | not recorded | 0/6 | 0/6 | 0.248 |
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
| `runs/tool-oracle-20261213.json` | 61 | 8115331e2f0e |
| `runs/dev-probe-20261213/q5-glm-flash.jsonl` | 32 | 13caa2793ae7 |
| `runs/dev-probe-20261213/q5-sonnet-latest.jsonl` | 32 | 1bd898b4aef4 |
