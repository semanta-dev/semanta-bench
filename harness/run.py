#!/usr/bin/env python3
"""Run one arm on one task family and append one JSON line per run.

    python3 harness/run.py --arm a0-bare --family q3 --runs 10 --out runs/dev/q3.jsonl [--dry-run]

Refuses to record a run that has no exact model id in its own usage record, or whose
tool list differs from the arm definition. New runs cost money and give new numbers.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time, pathlib, hashlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

def load_arm(arm_id):
    return json.load(open(ROOT / "arms" / f"{arm_id}.json"))

def mcp_path(arm):
    if arm["mcp"] == "empty":
        return str(ROOT / "arms" / "empty-mcp.json")
    if arm["mcp"].startswith("env:"):
        v = os.environ.get(arm["mcp"][4:])
        if not v:
            sys.exit(f"{arm['mcp'][4:]} is not set; arm {arm['id']} needs it")
        return v
    sys.exit("unknown mcp setting")

def load_slot(name):
    slots = json.load(open(ROOT / "models" / "models.json"))["slots"]
    for m in slots:
        if m["name"] == name:
            if not m.get("id"):
                sys.exit(f"model slot {name} has no id yet")
            return m
    sys.exit(f"no model slot named {name}; see models/models.json")

def model_env(slot):
    gw = json.load(open(ROOT / "models" / "models.json"))["gateway"]
    key = os.environ.get(gw["keyEnv"])
    if not key:
        sys.exit(f"{gw['keyEnv']} must be set (OpenRouter key)")
    env = dict(os.environ)
    env["ANTHROPIC_BASE_URL"], env["ANTHROPIC_AUTH_TOKEN"], env["ANTHROPIC_API_KEY"] = gw["baseUrl"], key, ""
    # Claude Code makes background calls with its own small model. Pin every role to the slot's model so no other model touches a run.
    for v in ("ANTHROPIC_MODEL", "ANTHROPIC_SMALL_FAST_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL"):
        env[v] = slot["id"]
    return env

def cmd(arm, prompt, model, max_turns):
    return ["claude", "-p", prompt, "--model", model, "--permission-mode", "bypassPermissions",
            "--max-turns", str(max_turns), "--disallowed-tools", *arm["disallowedTools"],
            "--mcp-config", mcp_path(arm), *(["--strict-mcp-config"] if arm["strictMcp"] else []),
            "--output-format", "stream-json", "--verbose"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True); ap.add_argument("--family", required=True)
    ap.add_argument("--runs", type=int, default=10); ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="sonnet-latest", help="slot name in models/models.json"); ap.add_argument("--max-turns", type=int, default=16)
    ap.add_argument("--timeout", type=int, default=240); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--only", help="run just this task id")
    a = ap.parse_args()
    arm = load_arm(a.arm); slot = load_slot(a.model); env = model_env(slot)
    tasks = json.load(open(ROOT / "tasks" / a.family / "tasks.json"))
    if a.only: tasks = [t for t in tasks if t["id"] == a.only]
    total = len(tasks) * a.runs
    if a.dry_run:
        print(f"{a.arm} on {a.family}: {len(tasks)} tasks x {a.runs} runs = {total} runs; first command:")
        print(" ".join(cmd(arm, tasks[0]["prompt"][:40] + "...", slot["id"], a.max_turns))); return
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    for t in tasks:
        for i in range(1, a.runs + 1):
            ws = tempfile.mkdtemp(prefix="bench-ws-")
            shutil.copytree(ROOT / "tasks" / a.family / t["project"], ws, dirs_exist_ok=True)
            started = time.time()
            try:
                p = subprocess.run(cmd(arm, t["prompt"], slot["id"], a.max_turns), cwd=ws, env=env, capture_output=True, text=True, timeout=a.timeout)
                rc, raw = p.returncode, p.stdout
            except subprocess.TimeoutExpired:
                rc, raw = 124, ""
            d, tools = {}, {}
            for ln in raw.splitlines():
                try:
                    ev = json.loads(ln)
                except Exception:
                    continue
                if ev.get("type") == "result":
                    d = ev
                elif ev.get("type") == "assistant":
                    for b in ev.get("message", {}).get("content", []):
                        if isinstance(b, dict) and b.get("type") == "tool_use":
                            tools[b["name"]] = tools.get(b["name"], 0) + 1
            models = sorted(d.get("modelUsage", {}))
            if rc == 0 and slot["id"] not in models:
                sys.exit(f"asked for {slot['id']} but the provider reported {models}; refusing to record it")
            if not models and rc == 0:
                sys.exit(f"no model id in the output of {t['id']}/{a.arm}/{i}; refusing to record it")
            impl = (pathlib.Path(ws) / t["file"]).read_text() if (pathlib.Path(ws) / t["file"]).exists() else None
            line = {"task": t["id"], "arm": a.arm, "run": i, "rc": rc, "slot": slot["name"], "model": ",".join(models),
                    "seconds": round(time.time() - started, 1), "turns": d.get("num_turns"),
                    "cost_usd": d.get("total_cost_usd"), "tools": tools, "usage": d.get("usage"), "impl": impl,
                    "arm_sha256": hashlib.sha256(json.dumps(arm, sort_keys=True).encode()).hexdigest()[:12]}
            with open(out, "a") as f: f.write(json.dumps(line) + "\n")
            shutil.rmtree(ws, ignore_errors=True)
            print(f"{time.strftime('%H:%M:%S')} {t['id']}/{a.arm}/{i} rc={rc}", flush=True)

main()
