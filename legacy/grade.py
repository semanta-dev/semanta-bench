import json, re, collections, sys
ORACLE={'vapp-v1':'dk_v1','vapp-v2':'dk_v2','webui-r17':'r_v17','webui-r18':'r_v18'}
def classify(task, impl):
    t=impl or ""
    if re.search(r'ABSTAIN',t): return 'abstain'
    if task.startswith('vapp'):
        if re.search(r'fetchData\s*\(\s*\{',t): return 'dk_v2'
        if re.search(r'fetchData\s*\(\s*[\'"`a-zA-Z_]',t): return 'dk_v1'
        return 'none'
    else:
        if re.search(r'createRoot\s*\(',t): return 'r_v18'
        if re.search(r'\brender\s*\([^)]*,',t): return 'r_v17'
        if re.search(r'\.render\s*\(',t): return 'r_v18'
        return 'none'
agg=collections.defaultdict(collections.Counter)
for l in open(sys.argv[1]):
    if not l.strip(): continue
    r=json.loads(l); cls=classify(r['task'],r['impl']); correct=(cls==ORACLE[r['task']])
    k=(r['task'],r['arm']); agg[k]['n']+=1; agg[k]['ok']+=int(correct)
    agg[k]['abstain']+=int(cls=='abstain'); agg[k]['wrongver']+=int(cls not in ('abstain','none') and not correct)
print(f"{'task':10}{'arm':9}{'n':>3}{'ver-correct':>12}{'abstain':>9}{'wrong-ver':>10}")
for (t,a),c in sorted(agg.items()):
    print(f"{t:10}{a:9}{c['n']:>3}{c['ok']:>12}{c['abstain']:>9}{c['wrongver']:>10}")
