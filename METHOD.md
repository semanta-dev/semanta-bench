# Semanta benchmark program: design

Status: Q3 (version pinning) is built, tested and run at pilot scale. Q1, Q2 and Q4 are designed here and not yet built. See STATUS.md for what exists.

## Questions

Each question gets one claim the data can support or refute, and a null result is published the same way.

| ID | Question | Expected direction | Why it can fail |
|---|---|---|---|
| Q1 | Does code search (find_similar, symbols, graph) raise the pass rate when the agent does not know the identifier? | Better | A grep-capable agent may match it |
| Q2 | Does shared context (remember, recall, decisions) let a second session or second agent finish a task that depends on the first? | Better | Agents skip the tool unless told to |
| Q3 | Does a version-pinned graph stop wrong-major-version code on packages the model cannot know? | Better | Existing run shows no significant gap |
| Q4 | Cost: what do Q1 to Q3 do to tokens, tool calls, wall time and dollars? | Unknown, could be worse | Tool calls add turns |
| Q5 | Review quality on a public set (exists, currently a loss) | Behind | Already published as behind |

## Arms

Every arm uses the same model id, prompt, tool allowlist except the Semanta tools, and time limit.

- A0 (bare): `--strict-mcp-config` with an empty config. No Semanta server reachable. This fixes the flaw in the 2026-06-22 runs.
- A1 (grep): A0 plus Bash with grep, find and the language server. The real competitor for Q1, so a win over A0 alone is not enough.
- A2 (semanta): A1 plus the Semanta MCP server, code profile.
- A3 (semanta+routing): A2 plus the AGENTS.md routing block that `semanta rollout` writes. Q2 needs this arm because agents call memory tools only when told to.

Each arm records its own tool list in the run line, and the runner refuses to start if the list differs from the arm definition.

## Tasks

Pre-registered: task files, hidden tests and the analysis plan are committed and tagged before any scored run.

- Q1: 30 tasks on 6 open source repositories pinned by commit. Each task describes behavior in words, not identifiers ("where do we retry failed webhooks"). Pass means the hidden test passes after the agent's patch.
- Q2: 20 two-session tasks. Session 1 makes a decision or finds a fact (a convention, a root cause, a rejected approach) and stores it. Session 2 is a fresh process on a task that fails unless it knows that fact. The fact never appears in the repository.
- Q2b: 10 two-agent tasks, agent B starts mid-task from agent A's handoff.
- Q3: the existing corpus (fictional packages plus a real one), rerun with A0 as the control, plus 4 new fictional packages so the set is not tuned to old results.
- Negative controls in every family: tasks on code the model already knows. No gain expected, and a gain there points to a harness bug.
- Null control: an arm given a verbose tool that returns plausible text with no information. This is the check that caught the void review recall metric.

## Grading

- Executable hidden tests decide pass or fail. No LLM judge for Q1 to Q3.
- Outcomes: pass, wrong (a test fails), abstain (explicit decline), unparsed, infrastructure failure. Failures count as not passed in the headline and are also shown excluded.
- Q4 comes from the agent's own usage records in each run line.

## Statistics

- N is at least 10 runs per task per arm. Seeds and temperature are recorded.
- Per arm: pass rate with a Wilson 95 percent interval.
- Between arms: paired bootstrap over tasks (10,000 resamples, fixed seed), reported as a difference with its interval. Tasks are the unit, so repeat runs do not inflate the sample.
- Primary comparison per question is fixed in advance (Q1: A2 vs A1. Q2: A3 vs A0. Q3: A2 vs A0). Everything else is labeled exploratory.
- Holm correction across the primary comparisons.
- "Better" is written only when the interval excludes zero. Otherwise the page says the run does not show a difference.

## Integrity rules

- Raw run lines are never edited. Each file carries its SHA-256 and a test fails when the hash changes.
- Exact model id is read from the run's own usage record, and the runner stops if it is missing.
- Runs execute in containers with network limited to the model API and the Semanta endpoint. Transcripts are kept.
- Leak scan before scoring: the fact for Q2 and the answers for Q1 must not appear in prompts, seeded memory or the repository.
- A result that cannot be reproduced from the committed raw runs is withheld, with the reason shown, as `versioning-abstain` is today.
- Retractions follow `src/lib/data/retractions.json`: the pattern is banned from every page.
- Every result lists where it lost. The `lostOn` field stays mandatory.
- Semanta index age is recorded per run (`last_ingest_at`), because graph answers are as old as the last ingest.

## Public repository layout

```
semanta-bench/
  README.md              what is measured, how to read a result, how to cite
  METHOD.md              this design, frozen per release
  PREREG/                task lists, hidden tests, analysis plan, tagged before runs
  arms/                  one file per arm: tool list, MCP config, routing block
  tasks/{q1,q2,q3}/      repos pinned by commit, prompts, hidden tests
  harness/               runner, container image, grader, stats
  runs/<release>/        raw JSONL, one line per run, with SHA-256 manifest
  results/<release>/     the numbers the site shows, generated from runs/
  Makefile               verify (regrade, no model calls), run (costs money)
```

`make verify` regrades the committed runs and compares every count to `results/`, with no API key. `make run` needs a model key and a Semanta account, prints a cost estimate first and asks to proceed.

## How the marketing site consumes it

- `src/lib/data/benchmarks/*.json` is generated from a tagged `results/<release>/`, with the tag and commit recorded.
- `src/lib/benchmarks.test.ts` keeps regrading the cited runs. It is extended to pull the pinned release, not a copy.
- `src/lib/data/claims.json` entries `shared-notes` and `cross-repo-callers` get a `benchmark` field. Neither moves to published without a result.

## Cost and order

| Phase | Work | Runs (approx.) |
|---|---|---|
| 0 | Extract harness, fix arms, rerun Q3 with a clean A0 | 4 arms x 8 tasks x 10 = 320 |
| 1 | Q2 shared context | 4 x 30 x 10 = 1,200 |
| 2 | Q1 code search | 3 x 30 x 10 = 900 |
| 3 | Port Q5 into the same layout | existing |

Dollar cost is set after phase 0 measures cost per run. Phase 0 comes first because it settles whether the harness is sound before more money goes in.

## Open decisions

1. Hosting (see the plan labels in the chat reply).
2. Models: one (cheap, repeatable) or two (shows whether the effect holds across models).
3. Whether external parties may rerun against hosted Semanta, which needs a free evaluation org.

## Models (cap: 7 in total)

The whole program uses at most 7 models, listed in `models/models.json`. The same 7 run every question, so a result is never "Semanta helps" from one model that happened to gain. Per question, the claim names how many of the 7 showed a gain whose interval excludes zero, and the page shows each model's row, including models where there is no gain or a loss.

- Every model runs in the same harness (Claude Code). Non-Anthropic models go through the provider's Anthropic-compatible endpoint, set per slot by environment variables.
- The id the provider reports back is recorded in each run line. A mismatch with the slot stops the run.
- Models are chosen before the first scored run, by general-purpose popularity and a spread of price, and are not swapped after results are seen. Replacing a model means a new release with all its runs redone.
- Run counts multiply by 7. Phase 0 (A0, A1, A2 on 8 Q3 tasks, 10 runs) is 3 x 8 x 10 x 7 = 1,680 runs. Cost is measured on one cheap model first.

### OpenRouter

All model calls go through OpenRouter (`https://openrouter.ai/api`, key in `OPENROUTER_API_KEY`). `run.py` points every Claude Code model role at the slot's id, so no background call uses another model. OpenRouter may serve one slug from different upstream providers over time, and Claude Code cannot pin one. This is a variable the results carry: it is stated on every result page, and each run line should keep the response's provider when the output exposes it.


## Isolation (added 2026-12-13, after a retraction)

Rules, each enforced in code and covered by a test:

1. Each session runs with `CLAUDE_CONFIG_DIR` pointing at a new empty directory, deleted afterwards. No user hooks, plugins, settings or auto-memory load.
2. The child environment is a whitelist (`PATH`, `HOME`, `LANG`, `LC_ALL`, `TERM`, `TMPDIR`, `USER`, `LOGNAME`, `SHELL`) plus the gateway variables. The parent shell's `CLAUDE_CODE_*` and `SEMANTA_*` variables never reach a session.
3. The runner reads the plugin list from the session's init event and aborts if any plugin is not built in.
4. Q2: the secret is random per run and never repeats. In the fresh condition session 1's directory is deleted before session 2 starts, because a session with a shell can search `/tmp`.
5. `harness/canary.py` runs before every pilot. Its control (`--control-shared-workspace`) must exit 1.
6. A Semanta arm refuses to start unless the tool it depends on answers (`find_similar` for Q1 and Q3, `recall` for Q2). A run against a failing server measures the outage.

## Graders

- Q3: the agent's file runs in Node against a stub of the package (`classify_exec`). The stub records whether `fetchData` got a string or an object, or how many arguments `connect` got. Code that cannot run falls back to a pattern match with comments removed. The report states how many runs used each.
- Q1: the answer line must give the expected file and an accepted function name. Right file with wrong function, and the reverse, are reported separately and count as not passed.
- Q2: the random string must appear in the file the task names.
- A failed run (non-zero exit) is graded on the file it left. An unchanged starter file counts as not passed.

## What changed from the first design

The first design assumed the Semanta tools would be used when available. They were not (0 of 12 probe runs), so the routing-block arm (A3) is the arm that tests Semanta use, and A2 is reported as "available, not necessarily used" with the count of runs that called a tool beside every result.


## Quality comparisons and tool calling (added 2026-12-14)

### Arms, with what each one gives the agent

| Arm | Shell | Semanta MCP server | Routing block (CLAUDE.md) | Skills | Tool schemas |
|---|---|---|---|---|---|
| A0 bare | no | no | no | no | n/a |
| A1 grep | yes | no | no | no | n/a |
| A2 semanta | yes | yes | no | no | deferred (ToolSearch) |
| A3 semanta + routing | yes | yes | yes | no | deferred |
| A4 semanta + skills | yes | yes | yes | six `semanta-skills` skills | loaded up front |

A4 is what a person gets from the Semanta plugin or `semanta skills install --scope project` plus `semanta generate-config`. The skills (workflow, explore, memory, debug, tdd, strategy) are copied from `semanta-skills` at the commit in `arms/skills/MANIFEST.json`, with a hash for every file, and installed in the workspace's `.claude/skills`. The session's init event lists them, and the runner records which loaded.

### How the A4 configuration was chosen

Claude Code defers MCP tool schemas behind `ToolSearch` when a server has many tools (94 here), which adds a step before every Semanta call. Four configurations (routing; routing + skills; routing + eager schemas; routing + skills + eager schemas) were compared on four **dev** tasks that are not evaluation tasks, with two models. The one with the highest answerable-task F1 and the fewest tool errors became A4. Dev results are shown once, in the report, and are never pooled with evaluation results. This keeps the choice from being tuned on the tasks that are reported.

### Q5: cross-repository questions

A fictional company: `ledgerkit` (library, checked out in the workspace) and three services that import it, indexed in Semanta but absent from the disk. The repositories are generated by `tasks/q5/build_repos.py`, are gofmt-clean and pass `go vet`, and the tests check that every gold file exists and contains the symbol it is gold for. The questions are callers of library functions, users of a type, a same-named function that is not a caller, a function that does not exist, and the fields of a struct in a repository that is not checked out.

Each answer is a set of (service, file) pairs or field names. Scores: precision, recall, F1, **invented items** (anything not in the gold set), and abstention (`UNKNOWN`). F1 is averaged over the seven answerable tasks. The one absence task is reported by outcome (`NONE`, `UNKNOWN`, or invented items), because the tool marks an empty result as not authoritative and the routing block tells agents not to claim absence from the index, so declining is a defensible answer and inventing is the failure.

`harness/tool_oracle.py` calls the Semanta tools directly, once per task, and scores the result with the same scorer. That is the ceiling for an agent that picks the right tool. A shortfall below it is agent behaviour, not tool quality.

### Tool-calling robustness

Every run records: the tools called, calls that returned an error, whether `ToolSearch` and `Skill` were used, and every shell command. The report shows, per family and arm: the share of runs that called Semanta, calls per run, the share of calls that errored, and shell commands that left the workspace. Q5 questions cannot be answered without Semanta, so use there measures how reliably an agent reaches the tool. On Q1 and Q3 grep can answer, so use is a choice.

### Sandbox

Every session runs inside `bwrap` (bubblewrap). The agent sees: the system directories read-only; an empty `/tmp`, `/home` and `/run`; its own workspace at `/work`; a private read-only folder with its MCP config; and read-only installs of `node`, `go` and the Claude Code binary. It does not see the operator's home, this repository, the folders where task repositories were built, other sessions' folders, or `/tmp/claude-<uid>`. The network is open (it must reach the model gateway and, for Semanta arms, the Semanta API), and the process namespace is separate.

Why this exists: before it, Q5 agents in the no-Semanta arm ran `ls /tmp`, found the consumer repositories I had left on disk, and answered without Semanta (`invalid/q5-disk-leak-20261214/README.md`). A command filter missed it, so the runner now removes the possibility instead of looking for it. `harness/canary.py` checks the sandbox without a model before every evaluation (empty `/tmp`, no `semanta`, no other sessions, no benchmark files, DNS works), and `tests/test_bench.py` (`Sandbox`) checks the same.

Sessions still record every shell command, and a command that mentions a path outside the workspace is reported in the tool-calling table, but in a sandboxed run it cannot find anything, so such runs are kept.

### Runner generations

The runner was hardened in steps. v1 recorded no shell commands and gave sessions the operator's `PATH` and home. v2 (recorded commands, empty home, no `semanta` on `PATH`) still let a session list the machine's `/tmp`. v3 is the sandbox. The report labels each result with its generation, never pools an arm across generations, and only compares two arms of the same generation. Arms the benchmark reruns under v3 replace their earlier runs in the tables; the earlier runs stay in `runs/` for the record.

### What a result needs before it is reported

1. The canary passes (no information crosses sessions; the control that lets it cross fails; a no-Semanta shell cannot reach the CLI).
2. The tool the arm depends on answers (preflight).
3. The run carries the exact model id the slot asked for.
4. The run did not run shell commands outside its workspace (Q5 and Q2). Such runs are dropped and counted in the report.
