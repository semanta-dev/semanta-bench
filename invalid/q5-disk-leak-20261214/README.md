# INVALID: Q5 first attempt (19 runs, stopped)

The consumer repositories that Q5 asks about were on the machine's disk, in folders I had left in `/tmp` while building and ingesting them. Agents in the no-Semanta arm ran `ls /tmp`, found them, and answered correctly without Semanta: two of three sampled Sonnet A1 runs returned `billing-svc invoice/fees.go`. Agents also ran `env` (which showed the session's variables) and probed `~/.cache` and `/home`.

Why the escape detector did not stop it: it matched `ls /tmp` only when `/tmp` was followed by a space or the end of the command, so `ls /tmp/ | head` passed. Detection is the wrong tool for this. The runner now starts every session in a `bwrap` sandbox that shows the agent only its own workspace (see `METHOD.md`, Sandbox).

Also found: Claude Code keeps per-session task output under `/tmp/claude-<uid>/`, readable by other sessions on the same machine; the sandbox removes that too. No secret was found in any recorded run file.
