import pickle, statistics as st, re
runs,T=pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
P={'opus':(0.2e-6,20e-6,5e-6),'sonnet':(0.1e-6,10e-6,2.5e-6)}
E1=[r for r in runs.values() if 'direct' not in r['exp'] and r['source']=='swe-rebench']
for model in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    rs=[r for r in E1 if r['model']==model and r['arm']==arm]
    hit=0; tot=0; val=0; span=[]; reads=0
    for r in rs:
        ts=T[r['id']]
        for i in range(1,len(ts)):
            p,t=ts[i-1],ts[i]
            tc='\n'.join(x['cmd'] for x in t['calls']); pr='\n'.join(x['res'] for x in p['calls'])
            rngs=re.findall(r"sed -n '?(\d+),(\d+)p'?\s+(\S+)", tc)
            if not rngs: continue
            reads+=1
            ok=False
            for a,b,f in rngs:
                fn=f.split('/')[-1].strip('"\'')
                # grep hits "path:line:" or "line:" lines in prev output mentioning file
                for m in re.finditer(r'(\S*'+re.escape(fn)+r'):(\d+)[:-]', pr):
                    if int(a)<=int(m.group(2))<=int(b): ok=True; break
                if not ok and fn in '\n'.join(x['cmd'] for x in p['calls']):
                    for m in re.finditer(r'^(\d+)[:-]', pr, re.M):
                        if int(a)<=int(m.group(1))<=int(b): ok=True; break
                if ok: span.append(int(b)-int(a)); break
            if ok:
                hit+=1; val+=t['cread']*P[model][0]+70*P[model][1]+85*P[model][2]
    n=len(rs); cost=st.mean(r['cost'] for r in rs)
    print(f'{model} {arm:9} sed-range turns/run {reads/n:.2f}; range covers a grep hit from prev turn {hit/n:.2f}/run (median span {st.median(span) if span else 0} lines) merge-value ${val/n:.4f} = {100*val/n/cost:.1f}%')
