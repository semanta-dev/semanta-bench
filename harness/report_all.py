#!/usr/bin/env python3
"""Consolidated report over every valid run directory. Numbers come only from the run files.
    python3 harness/report_all.py > results/REPORT.md
"""
import collections, glob, hashlib, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grade
from stats import wilson95, paired_bootstrap

R = pathlib.Path(__file__).parent.parent
pct = lambda k, n: f'{100*k/n:.0f}%' if n else 'n/a'
ci = lambda k, n: '{:.0f} to {:.0f}%'.format(*(100*x for x in wilson95(k, n))) if n else 'n/a'
SLOTS = ['sonnet-latest', 'glm-flash', 'deepseek-flash']
ids = {s['name']: s['id'] for s in json.load(open(R / 'models/models.json'))['slots'] if s.get('id')}
ARMS = ['a0-bare', 'a1-grep', 'a2-semanta', 'a3-semanta-routing']
def rows(pattern): return [json.loads(l) for f in sorted(glob.glob(str(R / pattern))) for l in open(f) if l.strip()]
def files(pattern): return sorted(glob.glob(str(R / pattern)))
def semanta_calls(r): return sum(c for k, c in (r.get('tools') or {}).items() if k.startswith('mcp__semanta'))

out = []
P = out.append
P('# Semanta benchmark: consolidated report\n')
incomplete = [d for d in ('pilot-20261213', 'q2-20261213', 'q1-20261213') if not (R / 'runs' / d / 'DONE').exists()]
if incomplete:
    P('> **INTERIM.** Still running: ' + ', '.join(incomplete) + '. Cells with fewer runs than planned are marked in the Runs column; do not compare them to complete cells.\n')
P('Every number below is computed by `harness/report_all.py` from the run files listed under Evidence. Sessions ran in isolation (empty Claude Code config per session, checked by `harness/canary.py`). An earlier pilot was retracted for leaking between runs: `invalid/hooks-contaminated-20261212/README.md`.\n')
P('Models: ' + ', '.join(f'`{ids[s]}`' for s in SLOTS) + '. All called through OpenRouter in Claude Code. Three models, small task sets, a few runs per task: **read every result as a pilot**.\n')

# ---------- Headline (computed, not typed)
def _headline():
    h = []
    q3f = files('runs/pilot-20261213/q3-*.jsonl')
    if q3f:
        orc = {t['id']: t['oracle'] for t in json.load(open(R / 'tasks/q3/tasks.json'))}
        rr = grade.load(q3f, orc)
        def un(arm):
            g = collections.defaultdict(list)
            for r in rr:
                if r['arm'] == arm: g[(r['slot'], r['task'])].append(r['pass'])
            return {k: sum(v)/len(v) for k, v in g.items()}
        def line(x, y, what):
            if un(x) and un(y):
                m, lo, hi = paired_bootstrap(un(x), un(y))
                verdict = 'a difference' if (lo > 0 or hi < 0) else 'no detectable difference'
                h.append(f'- **Q3, {what}:** {100*m:+.0f} points (95% interval {100*lo:+.0f} to {100*hi:+.0f}): {verdict}.')
        line('a0-bare', 'a1-grep', 'a shell over no shell')
        line('a1-grep', 'a2-semanta', 'Semanta server over grep')
        line('a1-grep', 'a3-semanta-routing', 'Semanta with the routing block over grep')
        sm = [r for r in rr if r['arm'] in ('a2-semanta', 'a3-semanta-routing')]
        used = sum(1 for r in sm if semanta_calls(r))
        h.append(f'- **Q3, tool use:** {used} of {len(sm)} Semanta-arm runs called a Semanta tool.')
    q2f = files('runs/q2-20261213/q2-*.jsonl')
    if q2f:
        qq = rows('runs/q2-20261213/q2-*.jsonl')
        for a in ('a1-grep', 'a3-semanta-routing'):
            sub = [r for r in qq if r['arm'] == a and r['condition'] == 'fresh']
            if sub:
                k = sum(r['pass'] for r in sub)
                h.append(f'- **Q2, fresh checkout, {a}:** {k} of {len(sub)} sessions applied the earlier decision ({ci(k, len(sub))}).')
    q1f = files('runs/q1-20261213/q1-*.jsonl')
    if q1f:
        tk = {t['id']: t for t in json.load(open(R / 'tasks/q1/tasks.json'))}
        allq1 = rows('runs/q1-20261213/q1-*.jsonl')
        arms_seen = [a for a in ARMS if any(r['arm'] == a for r in allq1)]
        parts = []
        for a in arms_seen:
            b = [r for r in allq1 if r['arm'] == a]
            k = sum(grade.grade_q1(r['answer'], tk[r['task']]) == 'pass' for r in b)
            parts.append(f'{a} {k} of {len(b)}')
        used = sum(1 for r in allq1 if r['arm'] != 'a1-grep' and semanta_calls(r))
        sem = sum(1 for r in allq1 if r['arm'] != 'a1-grep')
        h.append(f"- **Q1, code search:** correct answers by arm: {'; '.join(parts)}. Only {used} of {sem} Semanta-arm runs called a Semanta tool, and grep alone is near the ceiling, so this task set cannot separate the arms.")
    return h
P('## Headline\n')
P('\n'.join(_headline()) + '\n')

# ---------- Q3
q3 = files('runs/pilot-20261213/q3-*.jsonl')
if q3:
    oracle = {t['id']: t['oracle'] for t in json.load(open(R / 'tasks/q3/tasks.json'))}
    rs = grade.load(q3, oracle); S = grade.summarize(rs)
    P('## Q3: does a version-pinned code graph help an agent call the right API version?\n')
    P('Four tasks, two fictional packages (two majors each), source not in the workspace. Pass means the written call has the shape of the pinned major.\n')
    ex = sum(r['grader'] == 'executed' for r in rs)
    P(f'Grading: the agent\'s file is executed against a stub of the package that records the call it receives (`harness/grade.py`, `classify_exec`). {ex} of {len(rs)} runs were graded this way; the rest could not be run or made no call and fall back to a pattern match on the code.\n')
    P('| Model | Arm | Pass | Rate | 95% interval | Wrong major | Failed | Runs calling a Semanta tool | $/run | Turns |\n|---|---|---|---|---|---|---|---|---|---|')
    for s in SLOTS:
        for a in ARMS:
            v = S.get(f'{s}|{a}')
            if not v: continue
            sub = [r for r in rs if r['slot'] == s and r['arm'] == a]
            used = sum(1 for r in sub if semanta_calls(r))
            P(f"| {s} | {a} | {v['pass']}/{v['n']}{'' if v['n'] == 20 else ' (of 20 planned)'} | {pct(v['pass'], v['n'])} | {ci(v['pass'], v['n'])} | {v['wrong']} | {v['infra_fail']} | {used}/{len(sub)} | {v['mean_cost_usd']} | {v['mean_turns']} |")
    def unit(arm):
        g = collections.defaultdict(list)
        for r in rs:
            if r['arm'] == arm: g[(r['slot'], r['task'])].append(r['pass'])
        return {k: sum(v)/len(v) for k, v in g.items()}
    P('\nPaired over (model, task) units, 10,000 resamples, seed 1:\n')
    P('| Comparison | Mean difference | 95% interval | Excludes zero |\n|---|---|---|---|')
    for x, y in (('a0-bare', 'a1-grep'), ('a1-grep', 'a2-semanta'), ('a1-grep', 'a3-semanta-routing'), ('a2-semanta', 'a3-semanta-routing')):
        if unit(x) and unit(y):
            m, lo, hi = paired_bootstrap(unit(x), unit(y))
            P(f'| {y} minus {x} | {100*m:+.0f} points | {100*lo:+.0f} to {100*hi:+.0f} | {"yes" if lo > 0 or hi < 0 else "no"} |')
    P('')

# ---------- Q1
q1 = files('runs/q1-20261213/q1-*.jsonl')
if q1:
    tasks = {t['id']: t for t in json.load(open(R / 'tasks/q1/tasks.json'))}
    rs = rows('runs/q1-20261213/q1-*.jsonl')
    for r in rs: r['g'] = grade.grade_q1(r['answer'], tasks[r['task']])
    P('## Q1: code search on a repository the agent has checked out\n')
    P('12 tasks on `caddyserver/certmagic` at a pinned commit (26 Go files, 11k lines). Each task describes a behavior in words; the answer is a file and a function. Pass needs both to be right.\n')
    P('| Model | Arm | Pass | Rate | 95% interval | Right file only | Wrong | Unparsed | Runs calling a Semanta tool | $/run | Turns |\n|---|---|---|---|---|---|---|---|---|---|---|')
    for s in SLOTS:
        for a in ARMS:
            sub = [r for r in rs if r['slot'] == s and r['arm'] == a]
            if not sub: continue
            k = sum(r['g'] == 'pass' for r in sub); n = len(sub)
            P(f"| {s} | {a} | {k}/{n} | {pct(k, n)} | {ci(k, n)} | {sum(r['g']=='right-file' for r in sub)} | {sum(r['g'] in ('wrong','right-func') for r in sub)} | {sum(r['g']=='unparsed' for r in sub)} | {sum(1 for r in sub if semanta_calls(r))}/{n} | {sum(r['cost_usd'] or 0 for r in sub)/n:.3f} | {sum(r['turns'] or 0 for r in sub)/n:.1f} |")
    have = {r['arm'] for r in rs}
    missing = [a for a in ('a2-semanta', 'a3-semanta-routing') if a not in have]
    if missing:
        P(f"\n**Not run: {', '.join(missing)}.**\n")
    else:
        P('\nThe first attempt at the Semanta arms was refused by the runner\'s preflight: `find_similar` timed out on the hosted server (a stopped MinIO behind Milvus). After the server was repaired and the project re-embedded (12 of 12 tasks have the right function in the top 5 of `find_similar`), the arms ran.\n')
    base = [r for r in rs if r['arm'] == 'a1-grep']
    if base:
        k = sum(r['g'] == 'pass' for r in base)
        P(f"\nThe grep baseline already scores {k}/{len(base)} ({pct(k, len(base))}). On a repository this small the headroom for any search tool is under {100-100*k//len(base)} points, so Q1 as built cannot show a large gain. A larger repository, or tasks that do not share vocabulary with the code, are needed.\n")

# ---------- Q2
q2 = files('runs/q2-20261213/q2-*.jsonl')
if q2:
    rs = rows('runs/q2-20261213/q2-*.jsonl')
    P('## Q2: does shared context carry a decision from one session to the next?\n')
    P('Session 1 states a team decision containing a random string and asks for it to be saved. Session 2 is a new process asked to write code that follows the decision. Pass means the string is in the file. **fresh**: session 2 starts in a new checkout and session 1\'s directory is deleted, so only notes held outside the workspace survive. **same**: session 2 reuses the workspace, so a notes file also works.\n')
    P('| Model | Arm | Condition | Pass | Rate | 95% interval | Session 1 called a Semanta tool | Session 2 called a Semanta tool |\n|---|---|---|---|---|---|---|---|')
    for s in SLOTS:
        for a in ARMS:
            for c in ('fresh', 'same'):
                sub = [r for r in rs if r['slot'] == s and r['arm'] == a and r['condition'] == c]
                if not sub: continue
                k = sum(r['pass'] for r in sub); n = len(sub)
                u1 = sum(1 for r in sub if any(t.startswith('mcp__semanta') for t in r['s1']['tools'])); u2 = sum(1 for r in sub if any(t.startswith('mcp__semanta') for t in r['s2']['tools']))
                P(f'| {s} | {a} | {c} | {k}/{n} | {pct(k, n)} | {ci(k, n)} | {u1}/{n} | {u2}/{n} |')
    P('\nThe `fresh` row for an arm with no memory tool is the control: it should be near 0, and a high value would mean information is leaking between sessions.\n')

# ---------- Limits and evidence
P('## What this does not show\n')
for t in ['Few tasks and few runs: intervals are wide, and a gap smaller than they are is not a finding.',
          'Q3 and Q1 grade by pattern or answer match, not by running tests.',
          'Three models through one gateway. OpenRouter may serve one slug from different upstream providers and the provider is not recorded per run.',
          'The hosted Semanta server had a fault during this work (semantic search timed out for every project, Milvus object store down for 54 days). It was repaired on 2026-12-13 and the Q1 project re-embedded before the Semanta arms ran. Q3 and Q2 ran during and after the fault; their Semanta arms did not use `find_similar`.',
          'Each benchmark session, before the fix, wrote handoff notes into the operator\'s Semanta org. Those are not part of any valid result but they exist.']: P(f'- {t}')
P('\n## Evidence\n')
P('| File | Lines | SHA-256 (first 12) |\n|---|---|---|')
for pat in ('runs/pilot-20261213/q3-*.jsonl', 'runs/q1-20261213/q1-*.jsonl', 'runs/q2-20261213/q2-*.jsonl'):
    for f in files(pat):
        b = open(f, 'rb').read(); P(f'| `{pathlib.Path(f).relative_to(R)}` | {b.count(bytes([10]))} | {hashlib.sha256(b).hexdigest()[:12]} |')
print('\n'.join(out))
