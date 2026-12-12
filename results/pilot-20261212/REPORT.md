# Pilot: version-pinned API calls, three models, three arms

Run date 2026-12-12. 180 runs from 3 files. Harness: Claude Code through OpenRouter. This is a pilot, not a result: 4 tasks, 5 runs per task per arm.

## Setup

| Arm | Tools |
|---|---|
| A0 bare | no shell, no MCP server |
| A1 grep | shell (grep, find), no MCP server |
| A2 semanta | shell plus the Semanta MCP server |

| Model slot | OpenRouter id |
|---|---|
| deepseek-flash | `deepseek/deepseek-v4.1-flash-1017` |
| glm-flash | `z-ai/glm-5.3-flash` |
| sonnet-latest | `anthropic/claude-sonnet-5.5` |

Tasks: write a call to a package whose two majors differ (`veqdata` fetchData, `linkup` connect), for each pinned major. Both packages are fictional. Source is not in the workspace. Pass means the code uses the call shape of the pinned major. Grader: `harness/grade.py` (pattern match on the written code, same classifier as the 2026-06-22 run).

## Results by model

| Model | Arm | Pass | Rate | 95% interval | Wrong major | Failed run | $/run | Turns | Seconds |
|---|---|---|---|---|---|---|---|---|---|
| deepseek-flash | a0-bare | 6/20 | 30% | 15 to 52% | 2 | 13 | 0.8464 | 26.6 | 136.0 |
| deepseek-flash | a1-grep | 18/20 | 90% | 70 to 97% | 0 | 4 | 0.3324 | 15.2 | 156.5 |
| deepseek-flash | a2-semanta | 20/20 | 100% | 84 to 100% | 0 | 5 | 0.3501 | 13.7 | 115.1 |
| glm-flash | a0-bare | 11/20 | 55% | 34 to 74% | 6 | 0 | 0.1699 | 8.5 | 12.7 |
| glm-flash | a1-grep | 12/20 | 60% | 39 to 78% | 8 | 2 | 0.3008 | 14.8 | 62.8 |
| glm-flash | a2-semanta | 17/20 | 85% | 64 to 95% | 2 | 2 | 0.3487 | 12.5 | 89.4 |
| sonnet-latest | a0-bare | 9/20 | 45% | 26 to 66% | 9 | 0 | 0.0462 | 5.5 | 10.7 |
| sonnet-latest | a1-grep | 12/20 | 60% | 39 to 78% | 5 | 0 | 0.0443 | 3.3 | 14.8 |
| sonnet-latest | a2-semanta | 13/20 | 65% | 43 to 82% | 5 | 0 | 0.0463 | 3.4 | 23.7 |

## All models pooled

| Arm | Pass | Rate | 95% interval (runs as units) |
|---|---|---|---|
| a0-bare | 26/60 | 43% | 32 to 56% |
| a1-grep | 42/60 | 70% | 57 to 80% |
| a2-semanta | 50/60 | 83% | 72 to 91% |

## Paired difference over tasks

Unit is a (model, task) pair, so 12 units when all three models finished. 10,000 resamples, seed 1. The interval is wide because there are few units.

Note: A2 minus A1 is a difference between two arms that used the same tools in practice (see the probe below), so it is evidence about run-to-run noise, not about Semanta.

| Comparison | Mean difference | 95% interval | Excludes zero |
|---|---|---|---|
| a2-semanta minus a0-bare | +40 points | +20 to +62 | yes |
| a2-semanta minus a1-grep | +13 points | +2 to +30 | yes |
| a1-grep minus a0-bare | +27 points | -0 to +50 | no |

## Did the A2 models use Semanta?

Probe: 12 A2 runs (1 per task per model) with tool calls recorded. Runs that called any Semanta tool or ToolSearch: **0 of 12**. Every call was Bash, Read, Write or Edit.

The server connected (94 tools listed), but Claude Code defers MCP tool schemas behind ToolSearch, and no model loaded one. A2 was available, not used. The A2 lead over A1 above therefore cannot be credited to Semanta. It may be noise, or an effect of the longer tool list. The arm that tests Semanta use is A3 (routing block in AGENTS.md), which is not built yet: `run.py` ignores `routingBlock`.

| Model | Runs | Tool calls by name |
|---|---|---|
| deepseek-flash | 4 | {'Bash': 30, 'Write': 2, 'Read': 2, 'Edit': 1} |
| glm-flash | 4 | {'Bash': 46, 'Edit': 4, 'Read': 3} |
| sonnet-latest | 4 | {'Bash': 10, 'Write': 1} |

## What this does and does not show

- Read the "Excludes zero" column first. Where it says no, this pilot does not show a difference.
- A failed run (non-zero exit, usually a turn or time limit) is graded on the code it left. If the starter file is unchanged it counts as not passed; if code was written it is graded as written. Failures are listed in their own column and fall mostly on DeepSeek.
- A2 means the Semanta server was available, not that the model used it. The pilot run lines do not record tool calls; the probe above does, and it found no Semanta use. Read every A2 row as A1 plus an unused server.
- Wrong major is a confident answer in the other major's shape. No arm abstained in this pilot.
- The graph index for these packages dates from 2026-08-08 (check `get_project_structure`). The packages are fictional, so the models cannot know them from training.
- OpenRouter may route one slug to different upstream providers. The provider is not recorded per run here.
- Four tasks on two fictional packages, 5 runs each, one grader pattern. The 2026-06-22 run used a different prompt and is not pooled with this one.

## Evidence

| File | Runs | SHA-256 (first 12) |
|---|---|---|
| `runs/pilot-20261212/q3-deepseek-flash.jsonl` | 60 | 0f5a4b49dabf |
| `runs/pilot-20261212/q3-glm-flash.jsonl` | 60 | a5325d4cbb3f |
| `runs/pilot-20261212/q3-sonnet-latest.jsonl` | 60 | 310a859c373a |

Reproduce the numbers: `python3 harness/report.py runs/pilot-20261212`. New runs cost money and give new numbers.
