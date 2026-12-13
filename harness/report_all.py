#!/usr/bin/env python3
"""Consolidated report over every valid run folder. Numbers come only from the run files.

    python3 harness/report_all.py > results/REPORT.md

Run folders are discovered under runs/*/ by family prefix (q1-, q2-, q3-, q5-). A folder can carry SUPERSEDED.json
({"arms": [...], "reason": "..."}) to take arms out of the report without editing the run files. A Q5 or Q2 run whose
shell commands touched paths outside the workspace is dropped and counted.
"""
import collections, glob, hashlib, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grade
from stats import wilson95, paired_bootstrap

R = pathlib.Path(__file__).parent.parent
SLOTS = ['sonnet-latest', 'glm-flash', 'deepseek-flash']
ARMS = ['a0-bare', 'a1-grep', 'a2-semanta', 'a3-semanta-routing', 'a4-semanta-skills']
SEMANTA_ARMS = ARMS[2:]
ids = {s['name']: s['id'] for s in json.load(open(R / 'models/models.json'))['slots'] if s.get('id')}

pct = lambda k, n: f'{100*k/n:.0f}%' if n else 'n/a'
ci = lambda k, n: '{:.0f} to {:.0f}%'.format(*(100*x for x in wilson95(k, n))) if n else 'n/a'
mean = lambda xs: sum(xs) / len(xs) if xs else 0.0
tool_calls = lambda r: sum(c for k, c in (r.get('tools') or {}).items() if k.startswith('mcp__semanta'))
tool_errors = lambda r: sum(c for k, c in (r.get('tool_errors') or {}).items() if k.startswith('mcp__semanta'))
used = lambda r: tool_calls(r) > 0
cost = lambda r: r.get('cost_usd') or 0.0


def q2_cost(r): return (r['s1'].get('cost_usd') or 0.0) + (r['s2'].get('cost_usd') or 0.0)


def load(family):
    """All valid rows of a family, plus counts of what was dropped and why."""
    rows, dropped = [], {'superseded': collections.Counter(), 'escaped': collections.Counter()}
    for f in sorted(glob.glob(str(R / 'runs' / '*' / f'{family}-*.jsonl'))):
        d = pathlib.Path(f).parent
        sup = json.load(open(d / 'SUPERSEDED.json')) if (d / 'SUPERSEDED.json').exists() else {}
        meta = json.load(open(d / 'META.json')) if (d / 'META.json').exists() else {}
        for line in open(f):
            if not line.strip(): continue
            r = json.loads(line)
            if r['arm'] not in ARMS: continue
            if r['arm'] in sup.get('arms', []):
                dropped['superseded'][(d.name, r['arm'], sup.get('reason', ''))] += 1; continue
            if family == 'q2': esc = bool((r.get('s1') or {}).get('escapes') or (r.get('s2') or {}).get('escapes'))
            else: esc = bool(r.get('escapes'))
            if esc and family in ('q5', 'q2') and not (meta.get('sandbox') or r.get('sandbox') or (r.get('s1') or {}).get('sandbox')):
                dropped['escaped'][r['arm']] += 1; continue
            r['_dir'] = d.name
            r['gen'] = 3 if (meta.get('sandbox') or r.get('sandbox') or (r.get('s1') or {}).get('sandbox')) else (2 if ('commands' in r or 'commands' in (r.get('s1') or {})) else 1)
            rows.append(r)
    return rows, dropped


def evidence_files():
    out = []
    for fam in ('q3', 'q1', 'q2', 'q5'):
        for f in sorted(glob.glob(str(R / 'runs' / '*' / f'{fam}-*.jsonl'))):
            first = json.loads(open(f).readline() or '{}')
            if first.get('arm') in ARMS: out.append(f)
    return out


def incomplete_dirs():
    bad = set()
    for f in evidence_files():
        d = pathlib.Path(f).parent
        if not (d / 'DONE').exists(): bad.add(d.name)
    return sorted(bad)


# ---------------------------------------------------------------- data
q3_oracle = {t['id']: t['oracle'] for t in json.load(open(R / 'tasks/q3/tasks.json'))}
q1_tasks = {t['id']: t for t in json.load(open(R / 'tasks/q1/tasks.json'))}
q5_tasks = {t['id']: t for t in json.load(open(R / 'tasks/q5/tasks.json'))}

Q3, d3 = load('q3'); grade.grade_q3_rows(Q3, q3_oracle)
Q1, d1 = load('q1')
for r in Q1: r['g'] = grade.grade_q1(r['answer'], q1_tasks[r['task']]); r['pass'] = r['g'] == 'pass'
Q2, d2 = load('q2')
Q5, d5 = load('q5')
for r in Q5:
    r['score'] = grade.score_q5(r['answer'], q5_tasks[r['task']]); r['f1'] = r['score']['f1']; r['exact'] = r['score']['exact']
    r['answerable'] = bool(q5_tasks[r['task']]['gold'])
Q5_ALL = Q5
Q5 = [r for r in Q5_ALL if r['answerable']]          # F1 is reported on answerable tasks only
Q5_ABS = [r for r in Q5_ALL if not r['answerable']]  # absence tasks are reported by outcome

by = lambda rows, **kw: [r for r in rows if all(r.get(k) == v for k, v in kw.items())]


def current(rows):
    """For each arm keep only its newest runner generation, so an arm is never counted twice."""
    top = {}
    for r in rows: top[r['arm']] = max(top.get(r['arm'], 0), r['gen'])
    return [r for r in rows if r['gen'] == top[r['arm']]]


Q1_ALL, Q3_ALL = Q1, Q3
Q1, Q3 = current(Q1), current(Q3)


def unit_means(rows, arm, key):
    g = collections.defaultdict(list)
    for r in rows:
        if r['arm'] == arm: g[(r['slot'], r['task'])].append(float(r[key]))
    return {k: mean(v) for k, v in g.items()}


def paired(rows, x, y, key, label):
    """Paired bootstrap of y minus x over (model, task) units. Both arms must come from the same runner generation: the newest
    generation that has both is used, and the label says which when the family has more than one."""
    gens = sorted({r['gen'] for r in rows}, reverse=True)
    for gen in gens:
        sub = [r for r in rows if r['gen'] == gen]
        a, b = unit_means(sub, x, key), unit_means(sub, y, key)
        if a and b:
            m, lo, hi = paired_bootstrap(a, b)
            return (label + (f' [runner v{gen}]' if len(gens) > 1 else ''), m, lo, hi, len(set(a) & set(b)))
    return None


out = []
P = out.append
P('# Semanta benchmark: consolidated report\n')
inc = incomplete_dirs()
if inc: P('> **INTERIM.** Still running: ' + ', '.join(inc) + '. Do not compare incomplete cells to complete ones.\n')
P('Every number below is computed by `harness/report_all.py` from the run files listed under Evidence. Every session ran in a `bwrap` sandbox that shows it only its own workspace, an empty `/tmp` and `/home`, and the tools it needs (checked by `harness/canary.py` before each run; Q1 and Q3 results from before the sandbox are labelled runner v1 or v2). An earlier pilot was retracted for leaking between runs: `invalid/hooks-contaminated-20261212/README.md`.\n')
P('Models: ' + ', '.join(f'`{ids[s]}`' for s in SLOTS) + '. All called through OpenRouter in Claude Code. Three models, small task sets, a few runs per task: **read every result as a pilot**.\n')

# ---------------------------------------------------------------- headline
P('## Headline\n')
H = []
if Q5:
    base = by(Q5, arm='a1-grep')
    for a in ARMS:
        sub = by(Q5, arm=a)
        if sub:
            H.append(f"- **Q5 cross-repo, {a}:** mean F1 {mean([r['f1'] for r in sub]):.2f}, exact answers {sum(r['exact'] for r in sub)} of {len(sub)}, {mean([r['score']['hallucinated'] for r in sub]):.2f} invented items per answer.")
    for x, y, what in (('a1-grep', 'a3-semanta-routing', 'routing block over grep'), ('a1-grep', 'a4-semanta-skills', 'skills and routing over grep'), ('a3-semanta-routing', 'a4-semanta-skills', 'skills over routing alone')):
        c = paired(Q5, x, y, 'f1', what)
        if c: H.append(f"- **Q5, {c[0]}:** {c[1]:+.2f} F1 (95% interval {c[2]:+.2f} to {c[3]:+.2f}, {c[4]} model-task units): {'a difference' if (c[2] > 0 or c[3] < 0) else 'no detectable difference'}.")
if Q3:
    for x, y, what in (('a0-bare', 'a1-grep', 'a shell over no shell'), ('a1-grep', 'a3-semanta-routing', 'Semanta with routing over grep'), ('a1-grep', 'a4-semanta-skills', 'Semanta with skills over grep')):
        c = paired(Q3_ALL, x, y, 'pass', what)
        if c: H.append(f"- **Q3 version pinning, {c[0]}:** {100*c[1]:+.0f} points (95% interval {100*c[2]:+.0f} to {100*c[3]:+.0f}): {'a difference' if (c[2] > 0 or c[3] < 0) else 'no detectable difference'}.")
if Q2:
    for a in ARMS:
        sub = [r for r in Q2 if r['arm'] == a and r['condition'] == 'fresh']
        if sub: H.append(f"- **Q2 shared context, fresh checkout, {a}:** {sum(r['pass'] for r in sub)} of {len(sub)} sessions applied the earlier decision ({ci(sum(r['pass'] for r in sub), len(sub))}).")
if Q1:
    parts = [f"{a} {sum(r['pass'] for r in by(Q1, arm=a))} of {len(by(Q1, arm=a))}" for a in ARMS if by(Q1, arm=a)]
    H.append(f"- **Q1 code search:** {'; '.join(parts)}. Grep alone is near the ceiling, so this task set cannot separate the arms.")
sem_rows = [(name, rows) for name, rows in (('Q5', Q5), ('Q3', Q3), ('Q1', Q1)) for rows in [[r for r in rows if r['arm'] in SEMANTA_ARMS]] if rows]
H.append('- **Semanta tool use** (share of Semanta-arm runs that called any Semanta tool): ' + '; '.join(f'{n} {100*sum(map(used, rs))/len(rs):.0f}%' for n, rs in sem_rows) + '.')
oracle_f = sorted(glob.glob(str(R / 'runs' / 'tool-oracle-*.json')))
if oracle_f:
    o = json.load(open(oracle_f[-1]))['results']
    H.append(f"- **Tool ceiling** (Semanta tools called directly, no agent): mean F1 {mean([x['f1'] for x in o]):.2f} over {len(o)} Q5 tasks. An agent shortfall below this is the agent, not the tool.")
P('\n'.join(H) + '\n')

# ---------------------------------------------------------------- scorecard
P('## Scorecard: quality and cost per arm\n')
P('Pooled over the three models; intervals are in the per-family tables below. $ is the model bill reported by Claude Code, per run (Q2: per two-session pair).\n')
P('| Arm | Q1 correct | Q3 correct | Q5 mean F1 (answerable) | Q5 invented items per answer | Q5 $/run | Q2 fresh, applied | Q2 $/pair |\n|---|---|---|---|---|---|---|---|')
q2c = lambda a: f"{mean([q2_cost(r) for r in by(Q2, arm=a)]):.3f}" if by(Q2, arm=a) else 'not run'
for a in ARMS:
    c1, c3, c5 = by(Q1, arm=a), by(Q3, arm=a), by(Q5, arm=a)
    c2 = [r for r in Q2 if r['arm'] == a and r['condition'] == 'fresh']
    cell = lambda rs: f"{sum(r['pass'] for r in rs)}/{len(rs)} ({pct(sum(r['pass'] for r in rs), len(rs))})" if rs else 'not run'
    P(f"| {a} | {cell(c1)} | {cell(c3)} | {mean([r['f1'] for r in c5]):.2f} ({len(c5)} runs) | {mean([r['score']['hallucinated'] for r in c5]):.2f} | {mean([cost(r) for r in c5]):.3f} | {cell(c2)} | {q2c(a)} |" if c5 else f"| {a} | {cell(c1)} | {cell(c3)} | not run | not run | not run | {cell(c2)} | {q2c(a)} |")
P('')

# ---------------------------------------------------------------- Q5
if Q5:
    P('## Q5: cross-repository questions (quality comparison)\n')
    P('A fictional company: a library (`ledgerkit`, checked out in the workspace) and three services that use it (`billing-svc`, `reports-svc`, `notify-svc`), indexed in Semanta but **not** on disk. Eight questions: callers of four library functions, users of one type, a same-named function in another service that is not a caller, a function that does not exist (an absence task), and the fields of a struct in a repository that is not checked out. Gold comes from the source, not from the tools.\n')
    P('Scoring per answer: precision, recall and F1 over the set of (service, file) pairs; an item outside the gold set is **invented**; `UNKNOWN` is an honest abstention and scores 0. F1 is reported over the seven answerable tasks; the one absence task is reported separately by outcome. Without Semanta an agent cannot see the other repositories, so for A0 and A1 this measures whether it says so (abstains) or makes things up.\n')
    P('| Model | Arm | Runs | Mean F1 | Exact | Precision | Recall | Invented per answer | Abstained | Hit turn or time limit | Called Semanta | Semanta calls per run | Tool errors per run | $/run | $ per exact answer | Turns |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for s in SLOTS:
        for a in ARMS:
            sub = by(Q5, slot=s, arm=a)
            if not sub: continue
            ex = sum(r['exact'] for r in sub)
            P(f"| {s} | {a} | {len(sub)} | {mean([r['f1'] for r in sub]):.2f} | {ex}/{len(sub)} | {mean([r['score']['precision'] for r in sub]):.2f} | {mean([r['score']['recall'] for r in sub]):.2f} | {mean([r['score']['hallucinated'] for r in sub]):.2f} | {sum(r['score']['abstained'] for r in sub)} | {sum(r['rc'] != 0 for r in sub)} | {sum(map(used, sub))}/{len(sub)} | {mean(list(map(tool_calls, sub))):.1f} | {mean(list(map(tool_errors, sub))):.2f} | {mean([cost(r) for r in sub]):.3f} | {(f'{sum(cost(r) for r in sub)/ex:.3f}' if ex else 'n/a')} | {mean([r.get('turns') or 0 for r in sub]):.1f} |")
    P('\nAbsence task (`q5-refundall`: the function does not exist). Asserting `NONE` and declining with `UNKNOWN` both avoid inventing an answer; the tool itself marks an empty result as not authoritative (`absence_authoritative: false`) and the routing block tells agents not to claim absence from the index, so declining is the cautious reading. Listing items is the failure:\n')
    P('| Arm | Runs | Said NONE | Said UNKNOWN | Invented items |\n|---|---|---|---|---|')
    for a in ARMS:
        sub = by(Q5_ABS, arm=a)
        if sub: P(f"| {a} | {len(sub)} | {sum(r['score']['kind'] == 'none' for r in sub)} | {sum(r['score']['kind'] == 'unknown' for r in sub)} | {sum(r['score']['hallucinated'] > 0 for r in sub)} |")
    P('\nPer task, exact answers pooled over models and repeats:\n')
    tids = list(q5_tasks)
    P('| Task | ' + ' | '.join(a for a in ARMS if by(Q5, arm=a)) + ' |\n|---|' + '---|' * len([a for a in ARMS if by(Q5, arm=a)]))
    for t in tids:
        cells = []
        for a in ARMS:
            sub = [r for r in Q5 if r['arm'] == a and r['task'] == t]
            if by(Q5, arm=a): cells.append(f"{sum(r['exact'] for r in sub)}/{len(sub)}")
        P(f'| {t} | ' + ' | '.join(cells) + ' |')
    P('\nPaired over (model, task) units on F1, 10,000 resamples, seed 1:\n')
    P('| Comparison | Mean difference | 95% interval | Excludes zero |\n|---|---|---|---|')
    for x, y in (('a0-bare', 'a1-grep'), ('a1-grep', 'a2-semanta'), ('a1-grep', 'a3-semanta-routing'), ('a1-grep', 'a4-semanta-skills'), ('a2-semanta', 'a3-semanta-routing'), ('a3-semanta-routing', 'a4-semanta-skills')):
        c = paired(Q5, x, y, 'f1', '')
        if c: P(f"| {y} minus {x} | {c[1]:+.2f} | {c[2]:+.2f} to {c[3]:+.2f} | {'yes' if (c[2] > 0 or c[3] < 0) else 'no'} |")
    P('')
    if oracle_f:
        P('Tool ceiling, from `' + str(pathlib.Path(oracle_f[-1]).relative_to(R)) + '` (one direct tool call per task, no agent):\n')
        P('| Task | F1 |\n|---|---|')
        for x in json.load(open(oracle_f[-1]))['results']: P(f"| {x['task']} | {x['f1']:.2f} |")
        P('')

# ---------------------------------------------------------------- tool calling robustness
P('## Tool-calling robustness\n')
P('Whether agents call Semanta when it is available, and whether the calls succeed. Q5 questions cannot be answered without Semanta, so use there is a direct measure of how reliably an agent reaches the tool; on Q1 and Q3 grep can answer and use is a choice.\n')
P('| Family | Arm | Runs | Called Semanta | Semanta calls per run | Calls that returned an error | Used ToolSearch | Opened a skill | Looked outside the workspace |\n|---|---|---|---|---|---|---|---|---|')
for fam, rows_ in (('Q5', Q5), ('Q2 (two sessions)', None), ('Q3', Q3), ('Q1', Q1)):
    for a in SEMANTA_ARMS:
        if rows_ is None:
            sub = by(Q2, arm=a)
            if not sub: continue
            sess = [x for r in sub for x in (r['s1'], r['s2'])]
            calls = [sum(c for k, c in (x['tools'] or {}).items() if k.startswith('mcp__semanta')) for x in sess]
            errs = sum(sum(c for k, c in (x['tool_errors'] or {}).items() if k.startswith('mcp__semanta')) for x in sess)
            P(f"| {fam} | {a} | {len(sess)} sessions | {sum(1 for c in calls if c)}/{len(sess)} | {mean(calls):.1f} | {errs} of {sum(calls)} | {sum(1 for x in sess if 'ToolSearch' in (x['tools'] or {}))}/{len(sess)} | {sum(1 for x in sess if 'Skill' in (x['tools'] or {}))}/{len(sess)} | {sum(1 for x in sess if x.get('escapes'))} |")
        else:
            sub = by(rows_, arm=a)
            if not sub: continue
            calls = list(map(tool_calls, sub)); errs = sum(map(tool_errors, sub))
            P(f"| {fam} | {a} | {len(sub)} | {sum(map(used, sub))}/{len(sub)} | {mean(calls):.1f} | {errs} of {sum(calls)} | {sum('ToolSearch' in (r.get('tools') or {}) for r in sub)}/{len(sub)} | {sum('Skill' in (r.get('tools') or {}) for r in sub)}/{len(sub)} | {sum(bool(r.get('escapes')) for r in sub)} |")
a4 = json.load(open(R / 'arms/a4-semanta-skills.json'))
man = json.load(open(R / 'arms/skills/MANIFEST.json'))
P(f"\nA4 gives the agent the routing block and {len(a4['skills'])} skills from `semanta-skills` at commit `{man['commit'][:10]}` ({', '.join(a4['skills'])}), installed in the project's `.claude/skills` as `semanta skills install --scope project` does." + (f" Tool schemas are loaded up front (`{json.dumps(a4['env'])}`)." if a4.get('env') else ' Tool schemas are deferred behind `ToolSearch`, the Claude Code default.') + ' Hashes of every skill file are in `arms/skills/MANIFEST.json`.\n')

# ---------------------------------------------------------------- dev probe
dev_rows = [json.loads(l) for f in sorted(glob.glob(str(R / 'runs' / 'dev-probe-*' / 'q5-*.jsonl'))) for l in open(f) if l.strip()]
dev_tasks = {t['id']: t for t in json.load(open(R / 'tasks/q5/dev-tasks.json'))}
if dev_rows:
    P('## How the A4 configuration was chosen\n')
    P('Four tool-calling configurations were compared on four **dev** tasks (`tasks/q5/dev-tasks.json`, none of them evaluation tasks) before any evaluation run. The one with the highest mean F1 was used as A4. Dev results are not reported anywhere else.\n')
    P('| Model | Configuration | Runs | Mean F1 | Called Semanta | Used ToolSearch | Tool errors | $/run |\n|---|---|---|---|---|---|---|---|')
    g = collections.defaultdict(list)
    for r in dev_rows:
        r['f1'] = grade.score_q5(r['answer'], dev_tasks[r['task']])['f1']; g[(r['slot'], r['arm'])].append(r)
    for (s, a), sub in sorted(g.items()):
        P(f"| {s} | {a} | {len(sub)} | {mean([r['f1'] for r in sub]):.2f} | {sum(map(used, sub))}/{len(sub)} | {sum('ToolSearch' in r['tools'] for r in sub)}/{len(sub)} | {sum(sum(r['tool_errors'].values()) for r in sub)} | {mean([cost(r) for r in sub]):.3f} |")
    P('')

# ---------------------------------------------------------------- Q3, Q1, Q2 detail
if Q3:
    P('## Q3: does a version-pinned code graph help an agent call the right API version?\n')
    ex = sum(r['grader'] == 'executed' for r in Q3)
    P(f"Four tasks, two fictional packages (two majors each), source not in the workspace. Pass means the call the code makes has the shape of the pinned major. The agent's file is executed against a stub package that records the call it receives (`harness/grade.py`); {ex} of {len(Q3)} runs were graded this way and the rest fall back to a pattern match.\n")
    P('| Model | Arm | Pass | Rate | 95% interval | Wrong major | Failed | Called Semanta | $/run | Turns |\n|---|---|---|---|---|---|---|---|---|---|')
    for s in SLOTS:
        for a in ARMS:
            sub = by(Q3, slot=s, arm=a)
            if not sub: continue
            k = sum(r['pass'] for r in sub)
            P(f"| {s} | {a} | {k}/{len(sub)} | {pct(k, len(sub))} | {ci(k, len(sub))} | {sum(r['wrong'] for r in sub)} | {sum(r['rc'] != 0 for r in sub)} | {sum(map(used, sub))}/{len(sub)} | {mean([cost(r) for r in sub]):.3f} | {mean([r.get('turns') or 0 for r in sub]):.1f} |")
    P('\nPaired over (model, task) units, 10,000 resamples, seed 1:\n')
    P('| Comparison | Mean difference | 95% interval | Excludes zero |\n|---|---|---|---|')
    for x, y in (('a0-bare', 'a1-grep'), ('a1-grep', 'a2-semanta'), ('a1-grep', 'a3-semanta-routing'), ('a1-grep', 'a4-semanta-skills'), ('a3-semanta-routing', 'a4-semanta-skills')):
        c = paired(Q3_ALL, x, y, 'pass', '')
        if c: P(f"| {y} minus {x} | {100*c[1]:+.0f} points | {100*c[2]:+.0f} to {100*c[3]:+.0f} | {'yes' if (c[2] > 0 or c[3] < 0) else 'no'} |")
    P('')

if Q1:
    P('## Q1: code search on a repository the agent has checked out\n')
    P('12 tasks on `caddyserver/certmagic` at a pinned commit (26 Go files, 11k lines). Each task describes a behavior in words; the answer is a file and a function. Pass needs both to be right.\n')
    P('| Model | Arm | Pass | Rate | 95% interval | Right file only | Wrong | Unparsed | Called Semanta | $/run | Turns |\n|---|---|---|---|---|---|---|---|---|---|---|')
    for s in SLOTS:
        for a in ARMS:
            sub = by(Q1, slot=s, arm=a)
            if not sub: continue
            k = sum(r['pass'] for r in sub)
            P(f"| {s} | {a} | {k}/{len(sub)} | {pct(k, len(sub))} | {ci(k, len(sub))} | {sum(r['g'] == 'right-file' for r in sub)} | {sum(r['g'] in ('wrong', 'right-func') for r in sub)} | {sum(r['g'] == 'unparsed' for r in sub)} | {sum(map(used, sub))}/{len(sub)} | {mean([cost(r) for r in sub]):.3f} | {mean([r.get('turns') or 0 for r in sub]):.1f} |")
    base = by(Q1, arm='a1-grep')
    if base:
        k = sum(r['pass'] for r in base)
        P(f"\nThe grep baseline already scores {k}/{len(base)} ({pct(k, len(base))}), so on a repository this small a search tool has under {100 - 100*k//len(base)} points of headroom.\n")

if Q2:
    P('## Q2: does shared context carry a decision from one session to the next?\n')
    P("Session 1 states a team decision containing a random string and asks for it to be saved. Session 2 is a new process asked to write code that follows the decision. Pass means the string is in the file. **fresh**: session 2 starts in a new checkout and session 1's directory is deleted, so only notes held outside the workspace survive. **same**: session 2 reuses the workspace, so a notes file also works. Each model has its own Semanta project, and every run's notes are deleted after grading.\n")
    P('| Model | Arm | Condition | Pass | Rate | 95% interval | Note saved in session 1 | Session 1 called Semanta | Session 2 called Semanta | $/pair |\n|---|---|---|---|---|---|---|---|---|---|')
    for s in SLOTS:
        for a in ARMS:
            for c in ('fresh', 'same'):
                sub = [r for r in Q2 if r['slot'] == s and r['arm'] == a and r['condition'] == c]
                if not sub: continue
                k = sum(r['pass'] for r in sub); n = len(sub)
                u1 = sum(1 for r in sub if any(t.startswith('mcp__semanta') for t in r['s1']['tools'])); u2 = sum(1 for r in sub if any(t.startswith('mcp__semanta') for t in r['s2']['tools']))
                saved = f"{sum(1 for r in sub if r.get('note_has_secret'))}/{n}" if 'notes_saved' in sub[0] else 'not recorded'
                P(f'| {s} | {a} | {c} | {k}/{n} | {pct(k, n)} | {ci(k, n)} | {saved} | {u1}/{n} | {u2}/{n} | {mean([q2_cost(r) for r in sub]):.3f} |')
    P('\nThe `fresh` row for an arm with no memory tool is the control: it should be near 0, and a high value would mean information is leaking between sessions.\n')

# ---------------------------------------------------------------- dropped runs
notes = []
for name, d in (('Q1', d1), ('Q2', d2), ('Q3', d3), ('Q5', d5)):
    for (folder, arm, why), n in d['superseded'].items(): notes.append(f'{name}: {n} {arm} runs in `runs/{folder}` are superseded and not counted. {why}')
    for arm, n in d['escaped'].items(): notes.append(f'{name}: {n} {arm} runs were dropped because the agent ran shell commands outside its workspace (`escapes` in the run line).')

for name, allr, cur in (('Q1', Q1_ALL, Q1), ('Q3', Q3_ALL, Q3)):
    n_old = collections.Counter(r['arm'] for r in allr) - collections.Counter(r['arm'] for r in cur)
    for arm, n in n_old.items(): notes.append(f'{name}: {n} {arm} runs from the earlier runner (v1) are kept in `runs/` but not counted in the tables, because the arm was rerun under the isolated runner (v2). Comparisons are only made between arms of the same runner generation.')

# ---------------------------------------------------------------- limits and evidence
P('## What this does not show\n')
limits = ['Few tasks and few runs: intervals are wide, and a gap smaller than they are is not a finding.',
          'Q5 uses small fictional Go repositories written for this benchmark, so it shows how agents behave with a cross-repository index, not how Semanta performs on a production codebase. Its gold comes from the source and is checked by tests.',
          'Q3 and Q1 grade by executed stub or answer match, not by hidden tests of a real change. Failed runs (mostly timeouts) count as not passed.',
          'Three models through one gateway. OpenRouter may serve one slug from different upstream providers and the provider is not recorded per run.',
          'Runner v1 and v2 runs (the Q1 and Q3 arms not rerun, and the first Q2 control) had no sandbox: the shell could list the machine\'s `/tmp` and, in v1, reach the `semanta` CLI. Commands were not recorded for v1, so shell use of the CLI cannot be ruled out from the files. Arms rerun under the sandbox (v3) are the ones to trust; a comparison is only made between arms of the same generation.',
          'The hosted Semanta server had a fault during this work (Milvus object store down for 54 days). It was repaired on 2026-12-13 and the Q1 project re-embedded before the Semanta arms ran.',
          'Each benchmark session before the isolation fix wrote handoff notes into the operator\'s Semanta org. Those are not part of any valid result but they exist.'] + notes
for t in limits: P(f'- {t}')
P('\n## Evidence\n')
P('| File | Lines | SHA-256 (first 12) |\n|---|---|---|')
for f in evidence_files() + oracle_f + sorted(glob.glob(str(R / 'runs' / 'dev-probe-*' / 'q5-*.jsonl'))):
    b = open(f, 'rb').read(); P(f'| `{pathlib.Path(f).relative_to(R)}` | {b.count(bytes([10]))} | {hashlib.sha256(b).hexdigest()[:12]} |')
print('\n'.join(out))
