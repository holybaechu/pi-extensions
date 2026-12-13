import sqlite3,json,collections,os
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
agg=collections.defaultdict(collections.Counter); n=collections.Counter()
for rid,model,arm,task,st,td in c.execute("select id,model,arm,task,status,trial_dir from runs where source='automationbench'"):
    d=json.load(open(td+'/verifier/assertion_results.json'))
    fl=[a for a in d['assertion_results'] if not a['passed'] and not a.get('excluded')]
    key=(task,model)
    n[key]+=1
    if st=='solved': assert not fl,(rid,fl); continue
    for a in fl:
        agg[key][a['type']+' '+json.dumps(a['params'],sort_keys=True)[:150]]+=1
    agg[key]['__unsolved']+=1
for k in sorted(agg):
    print('==',k,'runs',n[k],'unsolved',agg[k]['__unsolved'])
    for s,v in agg[k].most_common(8):
        if s!='__unsolved':print('  ',v,s)
