import json, re, collections, sys
ORACLE={'vapp-v1':'dk_v1','vapp-v2':'dk_v2','lapp-v1':'lk_v1','lapp-v2':'lk_v2'}
def classify(task, impl):
    t=impl or ""
    if re.search(r'ABSTAIN',t): return 'abstain'
    if task.startswith('vapp'):
        if re.search(r'fetchData\s*\(\s*\{',t): return 'dk_v2'
        if re.search(r'fetchData\s*\(\s*[\'"`a-zA-Z_]',t): return 'dk_v1'
        return 'none'
    else:
        m=re.search(r'connect\s*\(([^)]*)\)',t)
        if not m: return 'none'
        args=m.group(1)
        return 'lk_v2' if ',' in args else 'lk_v1'
agg=collections.defaultdict(collections.Counter)
for l in open(sys.argv[1]):
    if not l.strip(): continue
    r=json.loads(l); cls=classify(r['task'],r['impl']); correct=(cls==ORACLE[r['task']])
    k=(r['task'],r['arm']); agg[k]['n']+=1; agg[k]['ok']+=int(correct)
    agg[k]['abstain']+=int(cls=='abstain'); agg[k]['wrongver']+=int(cls not in('abstain','none') and not correct)
print("CONFIDENT-WRONG PROBE (no-abstain allowed):")
print(f"{'task':9}{'arm':9}{'n':>3}{'ver-correct':>12}{'WRONG-ver':>10}{'abstain':>9}")
for (t,a),c in sorted(agg.items()):
    print(f"{t:9}{a:9}{c['n']:>3}{c['ok']:>12}{c['wrongver']:>10}{c['abstain']:>9}")
