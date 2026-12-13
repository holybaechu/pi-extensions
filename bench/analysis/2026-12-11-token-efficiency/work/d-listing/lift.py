"""Head-lift replay: for listing segments '| head -N' (N>=50) that returned exactly N path lines in SB, show the whole
listing digested instead (if it fits the cap). Cost added = digest(full) - digest(shown N); saving = later page-2 listing
blocks (digested) that would no longer be fetched + standalone page turns. Full listing = union of normalized paths seen in
any run of the task (all arms)."""
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-listing')
from lib import *
c=db()
CPT=2.25
def cwd_of(cmd):
    m=re.findall(r'cd\s+(/app[\w/]*)',cmd or ''); return (m[-1] if m else '/app').rstrip('/')
def norm(p,cwd):
    p=p.strip()
    if p.startswith('/'): return p
    if p.startswith('./'): p=p[2:]
    return cwd+'/'+p
runs=c.execute("select id,model,arm,task,status,cost from runs where exp not like '%direct' and source='shellbench'").fetchall()
info={r[0]:r for r in runs}
NT=dict(c.execute("select run,count(*) from turns group by run").fetchall())
U=collections.defaultdict(set)
allcalls=collections.defaultdict(list)
for run,turn,idx,cmd,res in c.execute("select c.run,c.turn,c.idx,c.cmd,c.result from calls c join runs r on r.id=c.run where r.exp not like '%direct' and r.source='shellbench' order by 1,2,3"):
    allcalls[run].append((turn,idx,cmd or '',res or ''))
    if CAPRE.search(res or ''): continue
    L,bl=blocks(res or ''); cw=cwd_of(cmd)
    for i,j,k in bl:
        if k=='p':
            for l in L[i:j]:
                q=norm(l,cw)
                if q.startswith('/app/') and '/node_modules/' not in q and '/.git/' not in q: U[info[run][3]].add(q)
for t in sorted(U): print('universe',t[:26],len(U[t]),'under /app/data:',sum(p.startswith('/app/data/') for p in U[t]))
ev=json.load(open('D:/Projects/epsilon/.audit/edge3/work/d-listing/st_events.json'))
agg=collections.defaultdict(lambda: collections.defaultdict(float))
for g in set((r[1],r[2]) for r in runs):
    agg[g]['cost']=sum(r[5] for r in runs if (r[1],r[2])==g); agg[g]['n']=sum(1 for r in runs if (r[1],r[2])==g)
done=set()
for e in ev:
    if e['source']!='shellbench' or e['kind']!='list' or e['op']!='head' or not e['full'] or e['N']<50: continue
    key=(e['run'],e['turn'],e['idx'])
    if key in done: continue
    done.add(key)
    run=e['run']; _,model,arm,task,st,cost=info[run]; p=PR[model]; N=NT[run]
    cl=allcalls[run]; k=[n for n,x in enumerate(cl) if (x[0],x[1])==(e['turn'],e['idx'])][0]
    t,i,cmd,res=cl[k]; cw=cwd_of(cmd)
    L,bl=blocks(res); blk=[L[a:b] for a,b,kk in bl if b-a==e['N']]
    if not blk: continue
    shown=blk[0]; shownn={norm(l,cw) for l in shown}
    # root: cwd; filters: approximate by excluding node_modules/.git
    full=[x for x in sorted(U[task]) if x.startswith(cw+'/')]
    rest=[x for x in full if x not in shownn]
    rel=lambda x: './'+x[len(cw)+1:]
    dfull=render_paths([rel(x) for x in full if x in shownn]+[rel(x) for x in rest])
    dshown=render_paths(shown)
    fits=len(dfull.encode())<=10240 and dfull.count('\n')<256
    unit=1.07*(p['w']+p['r']*max(N-t-2,0))
    add=(ptok(dfull)-ptok(dshown))*unit if fits else 0
    # page-2 saving: later calls in this run whose listing blocks show paths from `rest`
    save=0; turnsave=0
    restset=set(rest)
    for t2,i2,cmd2,res2 in cl[k+1:]:
        L2,bl2=blocks(res2); cw2=cwd_of(cmd2)
        for a,b,kk in bl2:
            seg=L2[a:b]
            if kk=='p' and sum(norm(l,cw2) in restset for l in seg)>=0.5*len(seg):
                save+=ptok(render_paths(seg))*1.07*(p['w']+p['r']*max(N-t2-2,0))
    g=(model,arm); a=agg[g]
    a['events']+=1; a['fits']+=fits; a['add$']+=add; a['save$']+=save; a['hidden_paths']+=len(rest)
print('\nhead-lift replay (SB, events = exact-N listing heads, N>=50); % of arm cost')
for g in sorted(agg):
    a=agg[g]
    if not a['events']: continue
    print(g,f"events={int(a['events'])} fits={int(a['fits'])} hidden paths/event={a['hidden_paths']/a['events']:.0f} add={100*a['add$']/a['cost']:.2f}% page2_saved={100*a['save$']/a['cost']:.2f}% net={100*(a['save$']-a['add$'])/a['cost']:+.2f}%")
