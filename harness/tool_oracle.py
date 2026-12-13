#!/usr/bin/env python3
"""Ceiling check for Q5: call the Semanta tools directly (no agent) and score what they return with the same scorer.
This is the best answer any agent could assemble from one well-chosen tool call per task. It separates the quality of the tool
from the behaviour of the agent. Uses the operator's own login. Prints one row per task."""
import json, pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grade

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = sys.argv[1] if len(sys.argv) > 1 else "tasks.json"

def call(tool, args):
    p = subprocess.run(["semanta", "call", tool, "-args", json.dumps(args)], capture_output=True, text=True, timeout=90)
    try: return json.loads(p.stdout)
    except Exception: return {}

def short(project): return project[len("bench-q5-"):] if project.startswith("bench-q5-") else project

def callers(symbol, library="ledgerkit"):
    """Files in other projects that depend on the library's symbol, taken from resolve_dependencies."""
    d = call("resolve_dependencies", {"symbol": symbol})
    pid = next((r["project_id"] for r in d.get("resolved", []) if r.get("project", "").endswith(library)), None)
    if pid: d = call("resolve_dependencies", {"symbol": symbol, "project_id": pid})
    out = set()
    for x in d.get("dependents", []):
        if x.get("project") and not x["project"].endswith(library):
            out.add((short(x["project"]), x["file"].split(":")[0]))
    return out

def fields(struct):
    """Field names of a struct, read from get_definition's body."""
    d = call("get_definition", {"symbol": struct}).get("definition", {})
    body = d.get("content", "")
    return {m.group(1) for m in re.finditer(r"^\s+([A-Z]\w*)\s+\S", body, re.M)}

def other_definers(name, library="ledgerkit"):
    """Services that define their own symbol with this name (not the library)."""
    d = call("search_symbols", {"query": name, "limit": 20})
    return {(short(d["projects"].get(x["project_id"], "")), x["file_path"]) for x in d.get("symbols", []) if x.get("name") == name and not d["projects"].get(x["project_id"], "").endswith(library)}

ORACLE = {
  "q5-applyfee": lambda: callers("ApplyFee"), "q5-splitteven": lambda: callers("SplitEven"), "q5-parsemoney": lambda: callers("ParseMoney"),
  "q5-formatmoney": lambda: callers("FormatMoney"), "q5-entry-users": lambda: callers("Entry"),
  "q5-refundall": lambda: callers("RefundAll"),
  "q5-own-applyfee": lambda: other_definers("ApplyFee"),
  "q5-invoice-fields": lambda: ("FIELDS", fields("InvoiceRequest")),
  "dev5-convert": lambda: callers("ConvertCurrency"), "dev5-reconcile": lambda: callers("Reconcile"),
  "dev5-roundhalf": lambda: callers("RoundHalfEven"), "dev5-account": lambda: callers("Account"),
}

tasks = json.load(open(ROOT / "tasks" / "q5" / FILE)); results = []
print(f"{'task':18}{'tool returned':60} P    R    F1")
for t in tasks:
    fn = ORACLE.get(t["id"])
    if not fn:
        print(f"{t['id']:18}(no direct single-call oracle defined)"); continue
    got = fn()
    if isinstance(got, tuple) and got[0] == "FIELDS":
        got = got[1]; ans = "\n".join(f"FIELD: {x}" for x in sorted(got)) or "UNKNOWN"
    else:
        ans = "\n".join(f"REPO: {r} FILE: {f}" for r, f in sorted(got)) or "NONE"
    s = grade.score_q5(ans, t)
    results.append({"task": t["id"], "f1": s["f1"], "precision": s["precision"], "recall": s["recall"], "exact": s["exact"]})
    print(f"{t['id']:18}{str(sorted(got))[:58]:60}{s['precision']:.2f} {s['recall']:.2f} {s['f1']:.2f}")

if len(sys.argv) > 2:
    json.dump({"file": FILE, "about": "Direct tool calls with no agent: the ceiling for an agent that picks the right tool.", "results": results}, open(sys.argv[2], "w"), indent=1)
