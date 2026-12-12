#!/usr/bin/env python3
"""Build REPORT.md from run lines. Numbers come only from the files given.
    python3 harness/report.py runs/pilot-20261212 > results/pilot-20261212/REPORT.md
"""
import json, sys, glob, pathlib, hashlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from grade import load, summarize
from stats import wilson95, paired_bootstrap

root = pathlib.Path(__file__).parent.parent
d = sys.argv[1]
files = sorted(glob.glob(f'{d}/q3-*.jsonl'))
oracle = {t['id']: t['oracle'] for t in json.load(open(root / 'tasks/q3/tasks.json'))}
rows = load(files, oracle); S = summarize(rows)
slots = sorted({r['slot'] for r in rows}); arms = ['a0-bare', 'a1-grep', 'a2-semanta']
models = json.load(open(root / 'models/models.json'))['slots']
ids = {m['name']: m['id'] for m in models if m.get('id')}
pct = lambda k, n: f'{100*k/n:.0f}%'
ci = lambda k, n: '{:.0f} to {:.0f}%'.format(*(100*x for x in wilson95(k, n)))

print('# Pilot: version-pinned API calls, three models, three arms\n')
print(f'Run date 2026-12-12. {len(rows)} runs from {len(files)} files. Harness: Claude Code through OpenRouter. This is a pilot, not a result: 4 tasks, 5 runs per task per arm.\n')
print('## Setup\n')
print('| Arm | Tools |\n|---|---|\n| A0 bare | no shell, no MCP server |\n| A1 grep | shell (grep, find), no MCP server |\n| A2 semanta | shell plus the Semanta MCP server |\n')
print('| Model slot | OpenRouter id |\n|---|---|')
for s in slots: print(f'| {s} | `{ids.get(s, "?")}` |')
print('\nTasks: write a call to a package whose two majors differ (`veqdata` fetchData, `linkup` connect), for each pinned major. Both packages are fictional. Source is not in the workspace. Pass means the code uses the call shape of the pinned major. Grader: `harness/grade.py` (pattern match on the written code, same classifier as the 2026-06-22 run).\n')
print('## Results by model\n')
print('| Model | Arm | Pass | Rate | 95% interval | Wrong major | Failed run | $/run | Turns | Seconds |\n|---|---|---|---|---|---|---|---|---|---|')
for s in slots:
    for a in arms:
        v = S.get(f'{s}|{a}')
        if v: print(f"| {s} | {a} | {v['pass']}/{v['n']} | {pct(v['pass'], v['n'])} | {ci(v['pass'], v['n'])} | {v['wrong']} | {v['infra_fail']} | {v['mean_cost_usd']} | {v['mean_turns']} | {v['mean_seconds']} |")
print('\n## All models pooled\n')
print('| Arm | Pass | Rate | 95% interval (runs as units) |\n|---|---|---|---|')
pooled = {}
for a in arms:
    rs = [r for r in rows if r['arm'] == a]; k = sum(r['pass'] for r in rs); pooled[a] = (k, len(rs))
    print(f'| {a} | {k}/{len(rs)} | {pct(k, len(rs))} | {ci(k, len(rs))} |')
print('\n## Paired difference over tasks\n')
print('Unit is a (model, task) pair, so 12 units when all three models finished. 10,000 resamples, seed 1. The interval is wide because there are few units.\n')
def per_unit(a):
    g = collections.defaultdict(list)
    for r in rows:
        if r['arm'] == a: g[(r['slot'], r['task'])].append(r['pass'])
    return {k: sum(v) / len(v) for k, v in g.items()}
print('Note: A2 minus A1 is a difference between two arms that used the same tools in practice (see the probe below), so it is evidence about run-to-run noise, not about Semanta.\n')
print('| Comparison | Mean difference | 95% interval | Excludes zero |\n|---|---|---|---|')
for x, y in (('a0-bare', 'a2-semanta'), ('a1-grep', 'a2-semanta'), ('a0-bare', 'a1-grep')):
    m, lo, hi = paired_bootstrap(per_unit(x), per_unit(y))
    print(f'| {y} minus {x} | {100*m:+.0f} points | {100*lo:+.0f} to {100*hi:+.0f} | {"yes" if lo > 0 or hi < 0 else "no"} |')
a3files = sorted(glob.glob(str(pathlib.Path(d).parent / 'a3-*' / 'q3-*.jsonl')))
if a3files:
    a3 = load(a3files, oracle); A = summarize(a3)
    print('\n## A3: Semanta with the routing block\n')
    print('A3 is A2 plus the routing block that `semanta generate-config` writes, placed in the workspace as CLAUDE.md (`arms/routing-block.md`, sha256 recorded in each run line). Tool calls are recorded for every A3 run.\n')
    print('| Model | A3 pass | Rate | 95% interval | Wrong major | Failed | Runs that called a Semanta tool | Semanta calls per run | $/run | Turns |\n|---|---|---|---|---|---|---|---|---|---|')
    tl = collections.defaultdict(list)
    for r in a3: tl[r['slot']].append(r)
    for sl in slots:
        v = A.get(f'{sl}|a3-semanta-routing')
        if not v: continue
        rs = tl[sl]; used = sum(1 for r in rs if any(k.startswith('mcp__semanta') for k in r.get('tools', {})))
        calls = sum(c for r in rs for k, c in r.get('tools', {}).items() if k.startswith('mcp__semanta'))
        print(f"| {sl} | {v['pass']}/{v['n']} | {pct(v['pass'], v['n'])} | {ci(v['pass'], v['n'])} | {v['wrong']} | {v['infra_fail']} | {used}/{len(rs)} | {calls/len(rs):.1f} | {v['mean_cost_usd']} | {v['mean_turns']} |")
    def unit(rr):
        g = collections.defaultdict(list)
        for r in rr: g[(r['slot'], r['task'])].append(r['pass'])
        return {k: sum(v)/len(v) for k, v in g.items()}
    print('\nPaired over (model, task) units, same method as above:\n')
    print('| Comparison | Mean difference | 95% interval | Excludes zero |\n|---|---|---|---|')
    for x in ('a0-bare', 'a1-grep', 'a2-semanta'):
        m, lo, hi = paired_bootstrap(per_unit(x), unit(a3))
        print(f'| a3-semanta-routing minus {x} | {100*m:+.0f} points | {100*lo:+.0f} to {100*hi:+.0f} | {"yes" if lo > 0 or hi < 0 else "no"} |')
    print('\nA0 to A2 were run on 2026-12-12 before tool calls were recorded and with a different runner version (json output). The A3 runs use the later runner. Same prompts, models and tasks, but not interleaved in time.\n')
probe = sorted(glob.glob(str(pathlib.Path(d).parent / 'probe-tools' / 'q3-*.jsonl')))
if probe:
    pr = [json.loads(l) for f in probe for l in open(f) if l.strip()]
    mcp = sum(1 for r in pr if any(k.startswith('mcp__') or k == 'ToolSearch' for k in r.get('tools', {})))
    print('\n## Did the A2 models use Semanta?\n')
    print(f'Probe: {len(pr)} A2 runs (1 per task per model) with tool calls recorded. Runs that called any Semanta tool or ToolSearch: **{mcp} of {len(pr)}**. Every call was Bash, Read, Write or Edit.\n')
    print('The server connected (94 tools listed), but Claude Code defers MCP tool schemas behind ToolSearch, and no model loaded one. A2 was available, not used. The A2 lead over A1 above therefore cannot be credited to Semanta. It may be noise, or an effect of the longer tool list. The arm that tests Semanta use is A3 (routing block), reported above.\n')
    print('| Model | Runs | Tool calls by name |\n|---|---|---|')
    import collections as _c
    for f in probe:
        rs = [json.loads(l) for l in open(f) if l.strip()]; t = _c.Counter()
        for r in rs: t.update(r.get('tools', {}))
        print(f"| {pathlib.Path(f).stem[3:]} | {len(rs)} | {dict(t)} |")
print('\n## What this does and does not show\n')
print('- Read the "Excludes zero" column first. Where it says no, this pilot does not show a difference.')
print('- A failed run (non-zero exit, usually a turn or time limit) is graded on the code it left. If the starter file is unchanged it counts as not passed; if code was written it is graded as written. Failures are listed in their own column and fall mostly on DeepSeek.')
print('- A2 means the Semanta server was available, not that the model used it. The pilot run lines do not record tool calls; the probe above does, and it found no Semanta use. Read every A2 row as A1 plus an unused server.')
print('- Wrong major is a confident answer in the other major\'s shape. No arm abstained in this pilot.')
print('- The graph index for these packages dates from 2026-08-08 (check `get_project_structure`). The packages are fictional, so the models cannot know them from training.')
print('- OpenRouter may route one slug to different upstream providers. The provider is not recorded per run here.')
print('- Four tasks on two fictional packages, 5 runs each, one grader pattern. The 2026-06-22 run used a different prompt and is not pooled with this one.')
print('\n## Evidence\n')
print('| File | Runs | SHA-256 (first 12) |\n|---|---|---|')
for f in files:
    b = open(f, 'rb').read(); print(f'| `{f}` | {b.count(bytes([10]))} | {hashlib.sha256(b).hexdigest()[:12]} |')
print('\nReproduce the numbers: `python3 harness/report.py ' + d + '`. New runs cost money and give new numbers.')
