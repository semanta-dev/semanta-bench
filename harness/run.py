#!/usr/bin/env python3
"""Run one arm on one task family and append one JSON line per run.

    python3 harness/run.py --arm a0-bare --family q3 --runs 10 --out runs/dev/q3.jsonl [--dry-run]

Refuses to record a run that has no exact model id in its own usage record, or whose
tool list differs from the arm definition. New runs cost money and give new numbers.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time, pathlib, hashlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

def repo_dir(family):
    """Clone the family's pinned repository into a cache once, return its path (with .git removed in the copy made per run)."""
    spec = ROOT / "tasks" / family / "repo.json"
    if not spec.exists():
        return None
    r = json.load(open(spec))
    cache = pathlib.Path.home() / ".cache" / "semanta-bench" / f"{r['name']}-{r['commit'][:12]}"
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", r["url"], str(cache)], check=True)
        subprocess.run(["git", "-C", str(cache), "checkout", "-q", r["commit"]], check=True)
        shutil.rmtree(cache / ".git")
    return cache

def load_arm(arm_id):
    return json.load(open(ROOT / "arms" / f"{arm_id}.json"))

def semanta_credentials():
    """Read the operator's Semanta login once. It goes only to the MCP server's own environment, never into the session's HOME or PATH."""
    cfg = json.load(open(pathlib.Path.home() / ".semanta" / "config.json"))
    return cfg["api_key"], cfg["api_url"]

def write_mcp_config(arm, dirpath, home):
    """Path of the MCP config for a session. 'empty' arms get the shared empty file; Semanta arms get a private file with credentials in the server's env."""
    if arm["mcp"] == "empty":
        return str(ROOT / "arms" / "empty-mcp.json")
    if arm["mcp"] != "semanta":
        sys.exit(f"unknown mcp setting {arm['mcp']!r}")
    key, url = semanta_credentials()
    exe = shutil.which("semanta")
    if not exe:
        sys.exit("semanta binary not found on the operator's PATH; a Semanta arm needs it for the MCP server")
    conf = {"mcpServers": {"semanta": {"command": exe, "args": ["serve"], "env": {"SEMANTA_API_KEY": key, "SEMANTA_API_URL": url, "HOME": home, "SEMANTA_HOME": os.path.join(home, ".semanta")}}}}
    path = os.path.join(dirpath, "mcp.json")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f: json.dump(conf, f)
    return path

def load_slot(name):
    slots = json.load(open(ROOT / "models" / "models.json"))["slots"]
    for m in slots:
        if m["name"] == name:
            if not m.get("id"):
                sys.exit(f"model slot {name} has no id yet")
            return m
    sys.exit(f"no model slot named {name}; see models/models.json")

ALLOWED_TOOLS = ("claude", "node", "npm", "npx", "go", "gofmt", "git")

def bench_path():
    """PATH for a session: a directory of links to a fixed set of tools, plus /usr/bin and /bin. The semanta binary is not on it, so a shell in a no-Semanta arm cannot call it."""
    d = pathlib.Path.home() / ".cache" / "semanta-bench" / "bin"
    d.mkdir(parents=True, exist_ok=True)
    for name in ALLOWED_TOOLS:
        real = shutil.which(name)
        if real:
            link = d / name
            if link.is_symlink() or link.exists(): link.unlink()
            link.symlink_to(os.path.realpath(real))
    return f"{d}:/usr/bin:/bin"

def model_env(slot):
    gw = json.load(open(ROOT / "models" / "models.json"))["gateway"]
    key = os.environ.get(gw["keyEnv"])
    if not key:
        sys.exit(f"{gw['keyEnv']} must be set (OpenRouter key)")
    # Whitelist, not a copy: the parent shell carries CLAUDE_CODE_* and SEMANTA_* session variables that must not reach a benchmark session.
    env = {k: v for k, v in os.environ.items() if k in ("LANG", "LC_ALL", "TERM", "TMPDIR", "USER", "LOGNAME", "SHELL")}
    env["PATH"] = bench_path()
    env["ANTHROPIC_BASE_URL"], env["ANTHROPIC_AUTH_TOKEN"], env["ANTHROPIC_API_KEY"] = gw["baseUrl"], key, ""
    # Claude Code makes background calls with its own small model. Pin every role to the slot's model so no other model touches a run.
    for v in ("ANTHROPIC_MODEL", "ANTHROPIC_SMALL_FAST_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL"):
        env[v] = slot["id"]
    return env

FAMILY_PREFLIGHT = {
    "q1": ("find_similar", {"query": "benchmark preflight", "limit": 1}),
    "q3": ("search_symbols", {"query": "fetchData", "limit": 1}),
    "q5": ("resolve_dependencies", {"symbol": "ApplyFee"}),
}

def done_keys(path):
    """(task, run) pairs already recorded in an output file, so an interrupted arm resumes instead of repeating paid runs."""
    keys = set()
    p = pathlib.Path(path)
    if p.exists():
        for l in open(p):
            if l.strip():
                r = json.loads(l); keys.add((r["task"], r["arm"], r["run"]))
    return keys

def preflight(arm, tool="find_similar", args=None):
    """A Semanta arm refuses to start unless semantic search answers. A run against a down tool measures the outage, not the tool."""
    if arm["mcp"] != "semanta":
        return
    args = args or {"query": "benchmark preflight", "limit": 1}
    t0 = time.time()
    p = subprocess.run(["semanta", "call", tool, "-args", json.dumps(args)], capture_output=True, text=True, timeout=60)
    if p.returncode != 0 or "deadline exceeded" in (p.stdout + p.stderr):
        sys.exit(f"preflight failed after {time.time()-t0:.0f}s: {tool} did not answer ({(p.stderr or p.stdout).strip()[:120]}). Not starting arm {arm['id']}. Use --skip-preflight only to record an outage run.")

def cmd(arm, prompt, model, max_turns, mcp=None):
    mcp = mcp or str(ROOT / "arms" / "empty-mcp.json")
    return ["claude", "-p", prompt, "--model", model, "--permission-mode", "bypassPermissions",
            "--max-turns", str(max_turns), "--disallowed-tools", *arm["disallowedTools"],
            "--mcp-config", mcp, *(["--strict-mcp-config"] if arm["strictMcp"] else []),
            "--output-format", "stream-json", "--verbose"]

def prepare_workspace(arm, src, ws=None):
    """Copy a task project into a new workspace and add what the arm provides: the routing block and the skills."""
    ws = ws or tempfile.mkdtemp(prefix="bench-ws-")
    shutil.copytree(src, ws, dirs_exist_ok=True)
    if arm.get("routingBlock"):
        (pathlib.Path(ws) / "CLAUDE.md").write_text((ROOT / "arms" / "routing-block.md").read_text())
    for name in arm.get("skills") or []:
        shutil.copytree(ROOT / "arms" / "skills" / name, pathlib.Path(ws) / ".claude" / "skills" / name)
    return ws

ESCAPE = re.compile(r"(\.semanta|semanta-bench|/home\b|\bsemanta\s+(call|ingest|login|serve)|api\.semanta\.dev|\bfind\s+(-\S+\s+)*/(\s|$)|\bls\s+(-\S+\s+)*/(tmp|home|root)?(\s|$)|\blocate\b)")

def invoke(arm, slot, env, ws, prompt, max_turns, timeout, isolate=True):
    """One headless Claude Code session in ws. Returns the parsed result event, tool-call counts and tool errors."""
    started = time.time()
    # A fresh, empty Claude Code config directory per session: no user hooks, plugins, settings or auto-memory can carry anything between runs.
    cfg = tempfile.mkdtemp(prefix="bench-cfg-")
    home = tempfile.mkdtemp(prefix="bench-home-")
    try:
        mcp = write_mcp_config(arm, cfg, home)
        senv = {**env, "HOME": home, **(arm.get("env") or {})}
        p = subprocess.run(cmd(arm, prompt, slot["id"], max_turns, mcp), cwd=ws, env=({**senv, "CLAUDE_CONFIG_DIR": cfg} if isolate else senv), capture_output=True, text=True, timeout=timeout)
        rc, raw = p.returncode, p.stdout
    except subprocess.TimeoutExpired as e:
        # Keep what the session printed before it was killed: the commands it ran are the evidence of why it ran long.
        rc, raw = 124, (e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""))
    finally:
        shutil.rmtree(cfg, ignore_errors=True)
        shutil.rmtree(home, ignore_errors=True)
    d, tools, tool_errors, names, init, commands = {}, {}, {}, {}, {}, []
    for ln in raw.splitlines():
        try:
            ev = json.loads(ln)
        except Exception:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            init = ev
        if ev.get("type") == "result":
            d = ev
        elif ev.get("type") == "assistant":
            for b in ev.get("message", {}).get("content", []):
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    tools[b["name"]] = tools.get(b["name"], 0) + 1
                    names[b["id"]] = b["name"]
                    if b["name"] == "Bash":
                        commands.append(str((b.get("input") or {}).get("command", ""))[:400])
        elif ev.get("type") == "user":
            for b in (ev.get("message", {}).get("content") or []):
                if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                    n = names.get(b.get("tool_use_id"), "?"); tool_errors[n] = tool_errors.get(n, 0) + 1
    foreign = [] if not isolate else [x.get("name") for x in init.get("plugins", []) if x.get("path") != "builtin"]
    if foreign:
        sys.exit(f"isolation broken: non-builtin plugins loaded {foreign}; refusing to record this run")
    return {"init_plugins": [x.get("name") for x in init.get("plugins", [])], "rc": rc, "d": d, "tools": tools, "tool_errors": tool_errors, "commands": commands[:40], "escapes": [c for c in commands if ESCAPE.search(c)][:10], "init_skills": sorted(x for x in init.get("skills", []) if "semanta" in str(x).lower()), "models": sorted(d.get("modelUsage", {})), "started": started, "seconds": round(time.time() - started, 1)}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True); ap.add_argument("--family", required=True)
    ap.add_argument("--runs", type=int, default=10); ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="sonnet-latest", help="slot name in models/models.json"); ap.add_argument("--max-turns", type=int, default=16)
    ap.add_argument("--timeout", type=int, default=240); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--skip-preflight", action="store_true"); ap.add_argument("--only", help="run just this task id"); ap.add_argument("--tasks-file", default="tasks.json", help="task list inside tasks/<family>/ (dev-tasks.json for configuration choice)")
    a = ap.parse_args()
    arm = load_arm(a.arm); slot = load_slot(a.model); env = model_env(slot)
    tasks = json.load(open(ROOT / "tasks" / a.family / a.tasks_file))
    if a.only: tasks = [t for t in tasks if t["id"] == a.only]
    total = len(tasks) * a.runs
    if a.dry_run:
        print(f"{a.arm} on {a.family}: {len(tasks)} tasks x {a.runs} runs = {total} runs; first command:")
        print(" ".join(cmd(arm, tasks[0]["prompt"][:40] + "...", slot["id"], a.max_turns))); return
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    have = done_keys(out)
    if all((t["id"], a.arm, i) in have for t in tasks for i in range(1, a.runs + 1)):
        print(f"{a.arm}: every run already recorded in {out}; nothing to do"); return
    if not a.skip_preflight:
        tool, targs = FAMILY_PREFLIGHT.get(a.family, FAMILY_PREFLIGHT["q1"]); preflight(arm, tool, targs)
    for t in tasks:
        for i in range(1, a.runs + 1):
            if (t["id"], a.arm, i) in have:
                continue
            src = repo_dir(a.family) if t["project"] == "@repo" else ROOT / "tasks" / a.family / t["project"]
            ws = prepare_workspace(arm, src)
            r = invoke(arm, slot, env, ws, t["prompt"], a.max_turns, a.timeout)
            rc, d, tools, tool_errors, models, started = r["rc"], r["d"], r["tools"], r["tool_errors"], r["models"], r["started"]
            if rc == 0 and slot["id"] not in models:
                sys.exit(f"asked for {slot['id']} but the provider reported {models}; refusing to record it")
            if not models and rc == 0:
                sys.exit(f"no model id in the output of {t['id']}/{a.arm}/{i}; refusing to record it")
            impl = None
            if t.get("file") and (pathlib.Path(ws) / t["file"]).exists():
                impl = (pathlib.Path(ws) / t["file"]).read_text()
            line = {"task": t["id"], "arm": a.arm, "run": i, "rc": rc, "slot": slot["name"], "model": ",".join(models),
                    "seconds": round(time.time() - started, 1), "isolated": True, "turns": d.get("num_turns"),
                    "cost_usd": d.get("total_cost_usd"), "tools": tools, "tool_errors": tool_errors, "commands": r["commands"], "escapes": r["escapes"], "init_skills": r["init_skills"], "answer": d.get("result"), "usage": d.get("usage"), "impl": impl,
                    "arm_sha256": hashlib.sha256(json.dumps(arm, sort_keys=True).encode()).hexdigest()[:12],
                    "routing_sha256": hashlib.sha256((ROOT / "arms" / "routing-block.md").read_bytes()).hexdigest()[:12] if arm.get("routingBlock") else None}
            with open(out, "a") as f: f.write(json.dumps(line) + "\n")
            shutil.rmtree(ws, ignore_errors=True)
            print(f"{time.strftime('%H:%M:%S')} {t['id']}/{a.arm}/{i} rc={rc}", flush=True)

if __name__ == "__main__":
    main()
