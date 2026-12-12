# INVALID: do not cite these results

Everything in this folder was produced by a runner that let the operator's own Claude Code configuration leak into every benchmark session. It is kept so the mistake is visible, not so the numbers can be used.

## What went wrong

The runner started `claude -p` with the machine's normal Claude Code user config and a full copy of the parent shell's environment. That config registers session hooks. Two of them matter:

- A `SessionStart` hook injected the most recent session's handoff note into the new session. The note contains the previous run's prompt and last answers. In all 268 benchmark transcripts checked, the injected note is present. Later runs therefore saw earlier runs' prompts and answers, across arms and models.
- A `UserPromptSubmit` hook appended extra instructions to every prompt, in every arm.

Plugins, auto-memory and pre/post tool hooks also loaded. Every arm, including the "bare" arm, was affected, so the comparison between arms is not interpretable either.

## How it was found

A second-session test (Q2) passed with an arm that called no memory tool at all. The session said the value came from "the session handoff note". The transcripts then showed the injection in every run.

## What replaced it

`harness/run.py` now gives each session an empty Claude Code config directory, a whitelisted environment, and aborts if any non-built-in plugin loads. `harness/canary.py` checks isolation before runs and has a control that must fail when information can cross. See `STATUS.md`.

## Contents

| Path | What it was |
|---|---|
| `pilot/` | 180 runs, three models, arms A0 to A2 (quoted in the retracted report) |
| `results/` | the retracted report |
| `probe-tools/`, `probe-a3/`, `smoke/` | small probes |
| `a3-20261212/`, `q1-a1-20261212/`, `q2-smoke/` | partial runs stopped when the problem was found |

Two findings from this period do hold, because they come from the harness and not from run outcomes: the first grader read call shapes inside comments (fixed in `harness/grade.py`), and the published 2026-06-22 marketing result is unaffected by that grader flaw (27 of 32 and 31 of 32 either way). The 2026-06-22 runs themselves predate this repo and were not checked for config leakage.
