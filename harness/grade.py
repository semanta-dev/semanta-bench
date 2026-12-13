#!/usr/bin/env python3
"""Grade q3 run lines. Same classifier as legacy/grade-cw.py. Prints a table per (slot, arm)
and writes results JSON. A run with rc != 0 and no code counts as not passed."""
import json, re, sys, collections, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from stats import wilson95, paired_bootstrap

def strip_comments(t):
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    return re.sub(r'(?m)(^|[^:])//.*$', r'\1', t)

def classify(task, impl):
    t = impl or ""
    if re.search(r'ABSTAIN', t): return 'abstain'
    t = strip_comments(t)
    if re.search(r'ABSTAIN', t): return 'abstain'
    if task.startswith('vapp'):
        if re.search(r'fetchData\s*\(\s*\{', t): return 'dk_v2'
        if re.search(r'fetchData\s*\(\s*[\'"`a-zA-Z_]', t): return 'dk_v1'
        return 'none'
    m = re.search(r'connect\s*\(([^)]*)\)', t)
    if not m: return 'none'
    return 'lk_v2' if ',' in m.group(1) else 'lk_v1'

STUBS = {
    'veqdata': 'export function fetchData(...args) { (globalThis.__calls ||= []).push(args.map(a => a === null ? "null" : typeof a)); return Promise.resolve({ rows: [], data: [] }); }\nexport default { fetchData };\n',
    'linkup': 'export function connect(...args) { (globalThis.__calls ||= []).push(args.map(a => a === null ? "null" : typeof a)); return { id: "c", close() {}, send() {}, on() {} }; }\nexport default { connect };\n',
}
ENTRY = {'vapp': ('src/load.ts', 'loadRows', '"http://bench.invalid/rows"'), 'lapp': ('src/conn.ts', 'openConn', '{ url: "http://bench.invalid", apiKey: "k" }')}

def classify_exec(task, impl):
    """Run the agent's file against a stub of the package and read the call shape it actually used.
    Returns 'dk_v1', 'dk_v2', 'lk_v1', 'lk_v2', or None when the code could not be run or made no call."""
    import json as _j, os, shutil, subprocess, tempfile
    if not impl or shutil.which('node') is None: return None
    kind = task[:4]; path, fn, arg = ENTRY[kind]; pkg = 'veqdata' if kind == 'vapp' else 'linkup'
    d = tempfile.mkdtemp(prefix='bench-grade-')
    try:
        os.makedirs(os.path.join(d, 'node_modules', pkg)); os.makedirs(os.path.join(d, 'src'))
        open(os.path.join(d, 'package.json'), 'w').write('{"type":"module"}')
        open(os.path.join(d, 'node_modules', pkg, 'package.json'), 'w').write(_j.dumps({'name': pkg, 'version': '0.0.0', 'type': 'module', 'main': 'index.js', 'exports': './index.js'}))
        open(os.path.join(d, 'node_modules', pkg, 'index.js'), 'w').write(STUBS[pkg])
        open(os.path.join(d, path), 'w').write(impl)
        open(os.path.join(d, 'run.mjs'), 'w').write(f'const m = await import("./{path}");\ntry {{ await m.{fn}({arg}); }} catch (e) {{}}\nconsole.log("CALLS:" + JSON.stringify(globalThis.__calls || []));\n')
        p = subprocess.run(['node', '--experimental-strip-types', '--no-warnings', 'run.mjs'], cwd=d, capture_output=True, text=True, timeout=20)
        line = [l for l in p.stdout.splitlines() if l.startswith('CALLS:')]
        if not line: return None
        calls = _j.loads(line[-1][6:])
        if not calls: return None
        first = calls[0]
        if kind == 'vapp': return 'dk_v2' if first and first[0] == 'object' else 'dk_v1'
        return 'lk_v2' if len(first) >= 2 else 'lk_v1'
    except Exception:
        return None
    finally:
        shutil.rmtree(d, ignore_errors=True)

def grade_q1(answer, task):
    """Pass iff the answer names the expected file and one accepted function. Both are required."""
    a = answer or ''
    m = re.search(r'FILE:\s*(\S+)\s+FUNC:\s*([A-Za-z_][\w.]*)', a)
    if not m: return 'unparsed'
    path, fn = m.group(1).strip('`*"\''), m.group(2).split('.')[-1]
    ok_file = path == task['expectFile'] or path.endswith('/' + task['expectFile'])
    ok_fn = fn in task['expectFunc']
    return 'pass' if ok_file and ok_fn else ('right-file' if ok_file else ('right-func' if ok_fn else 'wrong'))

def grade_q3_rows(rows, oracle):
    """Classify Q3 run lines in place: executed grader first, pattern match as the fallback. Adds cls, pass, wrong, grader."""
    for r in rows:
        cls = classify_exec(r['task'], r['impl']); r['grader'] = 'executed' if cls else 'pattern'
        cls = cls or classify(r['task'], r['impl'])
        r['cls'] = cls; r['pass'] = cls == oracle[r['task']]
        r['wrong'] = cls not in ('abstain', 'none') and not r['pass']
    return rows

def load(paths, oracle):
    rows = []
    for p in paths:
        for l in open(p):
            if l.strip(): rows.append(json.loads(l))
    return grade_q3_rows(rows, oracle)

def summarize(rows):
    g = collections.defaultdict(list)
    for r in rows: g[(r['slot'], r['arm'])].append(r)
    out = {}
    for (slot, arm), rs in sorted(g.items()):
        n = len(rs); k = sum(r['pass'] for r in rs)
        per_task = collections.defaultdict(list)
        for r in rs: per_task[r['task']].append(r['pass'])
        out[f'{slot}|{arm}'] = {
            'slot': slot, 'arm': arm, 'n': n, 'pass': k, 'wrong': sum(r['wrong'] for r in rs),
            'abstain': sum(r['cls'] == 'abstain' for r in rs), 'infra_fail': sum(r['rc'] != 0 for r in rs),
            'wilson95': [round(x, 3) for x in wilson95(k, n)],
            'per_task': {t: sum(v) / len(v) for t, v in per_task.items()},
            'mean_cost_usd': round(sum((r.get('cost_usd') or 0) for r in rs) / n, 4),
            'mean_turns': round(sum((r.get('turns') or 0) for r in rs) / n, 1),
            'mean_seconds': round(sum((r.get('seconds') or 0) for r in rs) / n, 1)}
    return out

if __name__ == '__main__':
    oracle = {t['id']: t['oracle'] for t in json.load(open(pathlib.Path(__file__).parent.parent / 'tasks/q3/tasks.json'))}
    s = summarize(load(sys.argv[1:], oracle))
    print(f"{'slot':16}{'arm':14}{'n':>4}{'pass':>5}{'wrong':>6}{'abst':>5}{'fail':>5}  95% CI        $/run  turns  s")
    for v in s.values():
        print(f"{v['slot']:16}{v['arm']:14}{v['n']:>4}{v['pass']:>5}{v['wrong']:>6}{v['abstain']:>5}{v['infra_fail']:>5}  [{v['wilson95'][0]:.2f},{v['wilson95'][1]:.2f}]  {v['mean_cost_usd']:>6}{v['mean_turns']:>6}{v['mean_seconds']:>6}")


# ---------------- Q5: cross-repository answers, scored as sets of (service, file) or field names
_ITEM = re.compile(r"REPO:\s*(\S+)\s+FILE:\s*(\S+)")
_FIELD = re.compile(r"FIELD:\s*([A-Za-z_]\w*)")

def _norm_repo(r):
    r = r.strip('`*"\'').lower()
    return r[len("bench-q5-"):] if r.startswith("bench-q5-") else r

def _norm_file(f):
    f = f.strip('`*"\',').lstrip("./")
    f = re.sub(r":\d+(-\d+)?$", "", f)
    return f

def parse_q5(answer, task):
    """Return (kind, items) where kind is 'items', 'none' (explicit NONE), 'unknown' (explicit UNKNOWN) or 'unparsed'."""
    a = answer or ""
    gold_fields = bool(task["gold"]) and "field" in task["gold"][0]
    if gold_fields:
        got = {m.group(1) for m in _FIELD.finditer(a)}
    else:
        got = {(_norm_repo(m.group(1)), _norm_file(m.group(2))) for m in _ITEM.finditer(a)}
    if got: return "items", got
    last = [l.strip().strip("`*") for l in a.strip().splitlines() if l.strip()]
    if any(l == "NONE" for l in last): return "none", set()
    if any(l == "UNKNOWN" for l in last): return "unknown", set()
    return "unparsed", set()

def score_q5(answer, task):
    """Quality of one answer. precision/recall/f1 against the gold set; hallucinated = items not in gold.
    For a task whose gold is empty, the right answer is NONE (f1 1.0); any listed item is hallucinated."""
    kind, got = parse_q5(answer, task)
    gold = ({x["field"] for x in task["gold"]} if task["gold"] and "field" in task["gold"][0] else {(x["repo"], x["file"]) for x in task["gold"]})
    tp = len(got & gold); fp = len(got - gold); fn = len(gold - got)
    if not gold:
        f1 = 1.0 if kind == "none" else 0.0
        prec = rec = f1
    else:
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / len(gold)
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"kind": kind, "tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec, "f1": f1,
            "exact": got == gold and kind in ("items", "none"), "hallucinated": fp, "abstained": kind == "unknown"}
