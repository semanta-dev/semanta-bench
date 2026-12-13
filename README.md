# semanta-bench

Methodology, harness and raw runs behind the numbers Semanta publishes about coding agents with and without its tools.

**Start here:** `results/REPORT.md` (the numbers), `METHOD.md` (how they are produced), `STATUS.md` (what is built, what is not), `invalid/` (results that were retracted and why).

## What is compared

Five arms, all in Claude Code through OpenRouter, three models, same prompts:

| Arm | Tools |
|---|---|
| A0 bare | no shell, no Semanta |
| A1 grep | shell (grep, find, read, edit) |
| A2 semanta | A1 plus the Semanta MCP server |
| A3 semanta + routing | A2 plus the routing block that `semanta generate-config` writes into the project |
| A4 semanta + skills | A3 plus six skills from `semanta-skills` and tool schemas loaded up front |

Four question families:

| Family | Question | Grading |
|---|---|---|
| Q1 code search | Given a description in words, which file and function implement it? (12 tasks, pinned `certmagic`) | the answer must name the right file and function |
| Q2 shared context | Does a decision stated in session 1 reach session 2? (6 tasks, random secret per run) | the secret string must appear in the file session 2 writes |
| Q3 version pinning | Does the agent call the API shape of the version the project pins? (4 tasks) | the agent's code is executed against a stub package that records the call it receives |
| Q5 cross-repo | Which services call this library function? What are the fields of a struct in a repository that is not checked out? (8 tasks on four fictional repositories) | precision, recall and F1 against gold from the source, invented items counted, absence task reported by outcome |

## How to check a result

```
make test     # unit tests; no network, no key
make verify   # test, then rebuild the report from the committed runs and diff it
```

Every number in `results/REPORT.md` is computed from the files listed in its Evidence table, by `harness/report_all.py`. A hash in that table that does not match the file is a failed check. New runs cost money and give different numbers.

## Isolation, and why it is strict

Every session runs in a `bwrap` sandbox that shows the agent only its own workspace (see `METHOD.md`, Sandbox). It exists because an earlier attempt let agents read the answer from the machine's disk.

The history below explains the earlier, weaker layers.


An earlier version of this benchmark was retracted. The operator's Claude Code hooks ran inside the benchmark sessions and passed earlier runs' notes to later ones (`invalid/hooks-contaminated-20261212/`). Now every session gets an empty Claude Code config directory and a whitelisted environment, the runner aborts if any non-built-in plugin loads, and `harness/canary.py` checks that a secret told to one session does not reach another. The canary also has a control that must fail when information can cross.

## Running it yourself

You need Claude Code, an OpenRouter key in `OPENROUTER_API_KEY`, and for A2 and A3 a Semanta login. See `harness/pilot.sh`, `harness/q1.sh`, `harness/q2.sh`. Each prints no cost estimate yet: the first pilot cost about $50 for 180 runs.

## Limits

Few tasks, few runs, three models, one gateway. Read results as a pilot. See the last section of `results/REPORT.md` and `STATUS.md`.
