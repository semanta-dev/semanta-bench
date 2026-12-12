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

def grade_q1(answer, task):
    """Pass iff the answer names the expected file and one accepted function. Both are required."""
    a = answer or ''
    m = re.search(r'FILE:\s*(\S+)\s+FUNC:\s*([A-Za-z_][\w.]*)', a)
    if not m: return 'unparsed'
    path, fn = m.group(1).strip('`*"\''), m.group(2).split('.')[-1]
    ok_file = path == task['expectFile'] or path.endswith('/' + task['expectFile'])
    ok_fn = fn in task['expectFunc']
    return 'pass' if ok_file and ok_fn else ('right-file' if ok_file else ('right-func' if ok_fn else 'wrong'))

def load(paths, oracle):
    rows = []
    for p in paths:
        for l in open(p):
            if not l.strip(): continue
            r = json.loads(l); cls = classify(r['task'], r['impl'])
            r['cls'] = cls; r['pass'] = cls == oracle[r['task']]
            r['wrong'] = cls not in ('abstain', 'none') and not r['pass']
            rows.append(r)
    return rows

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
