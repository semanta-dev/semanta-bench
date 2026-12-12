# semanta-bench

Public methodology and raw runs behind the numbers Semanta publishes. Read `METHOD.md` first.

- `arms/`: the four setups compared (bare, grep, Semanta, Semanta with routing). The runner refuses an arm that differs from its file.
- `tasks/`: task projects, prompts and oracles. Pre-registered in `PREREG/` before any scored run.
- `harness/run.py`: starts runs and appends one JSON line each. `--dry-run` prints the plan and costs nothing.
- `runs/`: raw run lines. Never edited; each file is listed with its SHA-256.
- `results/`: the figures a site may show, generated from `runs/`.
- `legacy/`: the 2026-06-22 versioning runs and their graders, kept unchanged. Their control arm could reach a Semanta server, so they are a lead, not a comparison.

Status: scaffold. No scored run exists yet. `tasks/q3/tasks.json` drops the sentence that told the model to use "code-intelligence tools", so the prompt is the same for every arm; results will not be pooled with `legacy/`.
