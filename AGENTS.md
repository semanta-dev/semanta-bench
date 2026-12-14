# AGENTS.md

Rules for coding agents working in this repository.

## Secrets: runs/ must never contain credentials

Run logs record every command a model session executed. Sessions have read the operator's
Semanta key from the MCP config and echoed it into commands (`SEMANTA_API_KEY=... cmd`,
`Authorization: Bearer ...`). That key was committed once and the history had to be rewritten.

### One-time setup per clone
1. Install gitleaks and make sure `gitleaks version` works.
2. Run `make hooks` (sets `core.hooksPath` to `.githooks`). The pre-commit hook scans staged
   changes and the pre-push hook scans outgoing commits, both using `.gitleaks.toml`.

### After every benchmark run, before `git add`
1. `make sanitize` redacts known credential shapes in `runs/` in place and prints counts only.
2. `make secrets` must exit 0 (sanitizer check, gitleaks on the working tree, gitleaks on history).
3. Only then `git add` and commit.

### Rules
- Never print, paste, quote or summarize a secret value in chat, commits, PRs or reports. Refer to
  it by file and line. Use `gitleaks ... --redact` and `make secrets`, never a raw `grep` of values.
- Never bypass hooks (`--no-verify`, `core.hooksPath` edits, deleting `.githooks`).
- Never commit `.env`, `arms/semanta-mcp.local.json` or anything under a session HOME.
- If a hook blocks you: run `make sanitize`, re-stage, retry. If it still blocks, stop and ask.
- If a secret reaches a pushed commit: tell the user to revoke it first, then rewrite history
  (`git filter-repo --replace-text`, then force-push) only with the user's explicit go-ahead.
- A new credential shape that the sanitizer misses: add it to `PATTERNS` in
  `scripts/sanitize-runs.py` and to `.gitleaks.toml` in the same commit.

### Harness
`harness/run.py` hands the Semanta key only to the MCP server process. Do not widen the
environment a session sees. A session that can read the key can write it into its log.
