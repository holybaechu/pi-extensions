# Leading `cd X` prefixes in candidate coding bash calls: classes and cost (output + carry).
import sqlite3,re,collections,posixpath
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(20e-6,5e-6,0.2e-6),'sonnet':(10e-6,2.5e-6,0.1e-6)}
TPC=0.45  # tokens per char of command text, from frame_fit slope 0.43-0.48
start={}
for run,t in c.execute("select run,text from system"):
    m=re.search(r'<cwd>\n([^\n]+)\n</cwd>',t or '')
    if m: start[run]=m.group(1)
nt={r:n for r,n in c.execute("select run,count(*) from turns group by run")}
lead=re.compile(r'^\s*cd\s+("[^"]+"|\'[^\']+\'|[^\s;&|]+)\s*(&&|;|\n)\s*')
agg=collections.defaultdict(collections.Counter); cost=collections.Counter(); nruns=collections.Counter()
for run,model,src,rc in c.execute("select id,model,source,cost from runs where arm='candidate' and source!='automationbench' and exp not like '%direct'"):
    po,pw,pr=PR[model]; k=(model,src); cost[k]+=rc; nruns[k]+=1
    S=start.get(run,'/'); end=S; T=nt[run]
    for turn,cmd in c.execute("select turn,args_json from calls where run=? and tool='bash' order by turn,idx",(run,)):
        import json; cmd=json.loads(cmd)['command']
        agg[k]['calls']+=1
        m=lead.match(cmd)
        # end dir of this call: last top-level cd (approx)
        cds=re.findall(r'(?:^|&&|;|\n)\s*cd\s+([^\s;&|]+)',cmd)
        if m:
            tgt=m.group(1).strip('"\'')
            absd=tgt if tgt.startswith('/') else posixpath.normpath(posixpath.join(S,tgt))
            later=max(T-turn-1,0)
            d=len(m.group(0))*TPC*(po+pw+pr*later)*0+len(m.group(0))*TPC*po + len(m.group(0))*TPC*0.6*(pw+pr*later)
            cls='start' if absd.rstrip('/')==S.rstrip('/') else ('sticky' if absd.rstrip('/')==end.rstrip('/') else 'new')
            rel=not tgt.startswith('/') and not tgt.startswith('~')
            agg[k][cls]+=1; agg[k]['$'+cls]+=d
            if rel: agg[k]['relative']+=1
            if rel and cls!='start': agg[k]['rel_nonstart']+=1
            if rel and end.rstrip('/')!=S.rstrip('/'): agg[k]['rel_would_break']+=1
        # next end dir
        if cds:
            e=S if not cmd.lstrip().startswith('cd') else S
            cur=S
            for t in cds:
                t=t.strip('"\'')
                if t.startswith('/'): cur=t
                elif t in ('-','~'): cur=S
                else: cur=posixpath.normpath(posixpath.join(cur,t))
            end=cur
        else: end=end  # unchanged under sticky semantics
for k in sorted(agg):
    a=agg[k]; n=nruns[k]
    print(k,'runs',n,{x:a[x] for x in ('calls','start','sticky','new','relative','rel_nonstart','rel_would_break')},
      ' %% of cost: all %.2f start %.2f sticky %.2f new %.2f'%tuple(100*v/cost[k] for v in (a['$start']+a['$sticky']+a['$new'],a['$start'],a['$sticky'],a['$new'])))
