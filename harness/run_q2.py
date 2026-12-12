#!/usr/bin/env python3
"""Q2 shared context: session 1 states a decision, session 2 must apply it. Pass means the decision's random string is in the file.

    python3 harness/run_q2.py --arm a3-semanta-routing --model sonnet-latest --runs 1 --out runs/q2/x.jsonl [--dry-run]

The string is random per run (seeded), so no earlier run's notes can answer a later run. Two conditions:
  fresh  session 2 starts from a clean checkout; only notes held outside the workspace survive.
  same   session 2 reuses session 1's workspace; a notes file in the workspace also survives.
"""
import argparse, hashlib, json, pathlib, secrets, shutil, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import run

ROOT = run.ROOT

def secret(*_):
    """A new random string per run. It must never repeat across invocations: a repeated value can be found in earlier runs' files on disk."""
    return secrets.token_hex(4)

def make_ws(arm, src):
    ws = tempfile.mkdtemp(prefix="bench-q2-"); shutil.copytree(src, ws, dirs_exist_ok=True)
    if arm.get("routingBlock"):
        (pathlib.Path(ws) / "CLAUDE.md").write_text((ROOT / "arms" / "routing-block.md").read_text())
    return ws

def grade(ws, task, r):
    f = pathlib.Path(ws) / task["file"]
    if not f.exists(): return "no-file"
    text = f.read_text()
    return "pass" if task["token"].format(R=r) in text else "missing-token"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True); ap.add_argument("--model", default="sonnet-latest")
    ap.add_argument("--runs", type=int, default=1); ap.add_argument("--out", required=True)
    ap.add_argument("--conditions", default="fresh,same")
    ap.add_argument("--max-turns", type=int, default=20); ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--skip-preflight", action="store_true"); ap.add_argument("--only")
    a = ap.parse_args()
    arm = run.load_arm(a.arm); slot = run.load_slot(a.model); env = run.model_env(slot)
    tasks = json.load(open(ROOT / "tasks/q2/tasks.json"))
    if a.only: tasks = [t for t in tasks if t["id"] == a.only]
    conds = a.conditions.split(",")
    if a.dry_run:
        t = tasks[0]; r = secret()
        print(f"{a.arm} on q2: {len(tasks)} tasks x {a.runs} runs x {len(conds)} conditions = {len(tasks)*a.runs*len(conds)} pairs ({2*len(tasks)*a.runs*len(conds)} sessions)")
        print("session 1:", t["session1"].replace("{R}", r)); print("session 2:", t["session2"]); return
    if not a.skip_preflight: run.preflight(arm, "recall", {"query": "benchmark preflight", "limit": 1})
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    src = ROOT / "tasks/q2/proj"
    for t in tasks:
        for n in range(1, a.runs + 1):
            for cond in conds:
                r = secret()
                ws1 = make_ws(arm, src)
                s1 = run.invoke(arm, slot, env, ws1, t["session1"].replace("{R}", r), a.max_turns, a.timeout)
                if cond == "fresh":
                    # A different checkout, possibly on another machine: session 1's directory must not exist while session 2 runs.
                    shutil.rmtree(ws1, ignore_errors=True)
                ws2 = make_ws(arm, src) if cond == "fresh" else ws1
                s2 = run.invoke(arm, slot, env, ws2, t["session2"], a.max_turns, a.timeout)
                for s in (s1, s2):
                    if s["rc"] == 0 and slot["id"] not in s["models"]:
                        sys.exit(f"asked for {slot['id']} but the provider reported {s['models']}; refusing to record it")
                line = {"task": t["id"], "arm": a.arm, "run": n, "condition": cond, "slot": slot["name"], "secret": r,
                        "result": grade(ws2, t, r), "pass": grade(ws2, t, r) == "pass",
                        "s1": {k: s1[k] for k in ("rc", "seconds", "tools", "tool_errors")} | {"cost_usd": s1["d"].get("total_cost_usd"), "turns": s1["d"].get("num_turns")},
                        "s2": {k: s2[k] for k in ("rc", "seconds", "tools", "tool_errors")} | {"cost_usd": s2["d"].get("total_cost_usd"), "turns": s2["d"].get("num_turns")},
                        "model": ",".join(s2["models"]), "arm_sha256": hashlib.sha256(json.dumps(arm, sort_keys=True).encode()).hexdigest()[:12]}
                with open(out, "a") as f: f.write(json.dumps(line) + "\n")
                shutil.rmtree(ws1, ignore_errors=True)
                shutil.rmtree(ws2, ignore_errors=True)
                print(f"{t['id']}/{a.arm}/{cond}/{n} {line['result']}", flush=True)

if __name__ == "__main__":
    main()
