exec(open('load.py').read())
def ncut(rid): return sum('Full output: /tmp/pi-bash-' in (cl['res'] or '') for t in turns[rid] for cl in calls.get((rid,t['idx']),[]))
def nlook(rid): return sum(turn_kind(rid,t)=='look' for t in turns[rid])
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    byt=collections.defaultdict(lambda: collections.defaultdict(list))
    for rid,r in runs.items():
        if r['model']==m and r['source']==s: byt[r['task']][r['arm']].append(rid)
    for grp in ('nocut','cut'):
        dd=[];dc=[];n=0;dt=[]
        for tk,A in byt.items():
            C=[x for x in A['candidate'] if (ncut(x)==0)==(grp=='nocut')]
            if not C: continue
            n+=len(C)
            cl=st.mean(nlook(x) for x in C); ct=st.mean(runs[x]['turns'] for x in C)
            dd.append(cl-st.mean(nlook(x) for x in A['default'])); dc.append(cl-st.mean(nlook(x) for x in A['codemode']))
            dt.append(ct-st.mean(runs[x]['turns'] for x in A['default']))
        print(m,s,grp,'cand runs',n,'tasks',len(dd),'look-turn diff vs default %+.2f vs codemode %+.2f; total turns vs default %+.2f'%(st.mean(dd),st.mean(dc),st.mean(dt)))
