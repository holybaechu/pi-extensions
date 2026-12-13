"""Per SB task: largest uncut recorded listing (any arm); its raw and digested size vs cap (10240 B / 256 lines).
Plus: next-page turns after exact-N heads: standalone vs mixed, and their cost."""
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-listing')
from lib import *
c=db()
best={}
for run,task,arm,cmd,res in c.execute("select c.run,r.task,r.arm,c.cmd,c.result from calls c join runs r on r.id=c.run where r.exp not like '%direct' and r.source='shellbench'"):
    res=res or ''
    if CAPRE.search(res): continue
    L,bl=blocks(res)
    for i,j,k in bl:
        if k!='p': continue
        if j-i> best.get(task,(0,))[0]: best[task]=(j-i,run,arm,(cmd or '')[:90],L[i:j])
print('task  paths  raw_bytes raw_lines -> digest_bytes digest_lines (fits cap?)  [series off]')
for task,(n,run,arm,cmd,seg) in sorted(best.items()):
    raw='\n'.join(seg); d=render_paths(seg,True); g=render_paths(seg,False)
    rb=len(raw.encode()); db_=len(d.encode()); gl=g.count('\n')+1
    print(f"{task[:28]:28} {n:4} {rb:6} {n:4} -> {db_:6} {d.count(chr(10))+1:4} fits={db_<=10240 and d.count(chr(10))<256} | group-only {len(g.encode())} B {gl} lines  run {run} {arm} {cmd!r}")
# next page turns
ev=json.load(open('D:/Projects/epsilon/.audit/edge3/work/d-listing/st_events.json'))
T={(r,i):(co,cr,cw,cost) for r,i,co,cr,cw,cost in c.execute("select run,idx,c_output,c_read,c_write,cost from turns")}
runcost=dict(c.execute("select id,cost from runs").fetchall())
agg=collections.defaultdict(lambda:[0,0,0.0,0.0])
for e in ev:
    if e['op'] not in ('tail+','sedn') or e['kind']!='list' or e['source']!='shellbench': continue
    cl=c.execute("select cmd from calls where run=? and turn=?",(e['run'],e['turn'])).fetchall()
    cmds=' ; '.join(x[0] or '' for x in cl)
    segs=[s for s in re.split(r'\n|;|&&',cmds) if s.strip() and not re.match(r'\s*cd\b',s)]
    standalone=all(re.search(r'\b(find|ls|wc|echo)\b',s) for s in segs)
    co,cr,cw,cost=T[(e['run'],e['turn'])]
    a=agg[(e['model'],e['arm'])]; a[0]+=1; a[1]+=standalone
    if standalone: a[2]+=co+cr; a[3]+=(co+cr)/runcost[e['run']]
for g in sorted(agg):
    a=agg[g]; print(g,'page calls',a[0],'standalone',a[1],'standalone turn out+read $',round(a[2],4))
