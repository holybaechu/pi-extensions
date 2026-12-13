import sqlite3,collections,re,os
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(5e-6,0.2e-6),'sonnet':(2.5e-6,0.1e-6)}
runs={r[0]:r[1:] for r in c.execute("select id,model,arm,source,cost from runs where exp not like '%direct' and source!='automationbench' and arm='candidate'")}
N=dict(c.execute("select run,count(*) from turns group by run"))
T={(r[0],r[1]):r[2:] for r in c.execute("select run,idx,output,cache_write from turns")}
P=re.compile(r'^\.?/?[\w.@+-]+(/[\w .@+()-]+)+/?$')
tot=collections.Counter();pathch=collections.Counter();save=collections.Counter();allch=collections.Counter()
ratio=[]
pertn=collections.defaultdict(lambda:[0,0])
for rid,(m,a,s,cost) in runs.items(): tot[(m,s)]+=cost
for run,turn,res in c.execute("select run,turn,result from calls"):
    if run not in runs: continue
    m,a,s,cost=runs[run]; res=res or ''
    L=res.split('\n'); allch[(m,s)]+=len(res)
    pl=[l for l in L if P.match(l.strip()) and ' ' not in l.strip()]
    if len(pl)>=5:
        ch=sum(len(l)+1 for l in pl); pathch[(m,s)]+=ch
        g=collections.defaultdict(list)
        for l in pl: d,b=os.path.split(l.strip()); g[d].append(b)
        new=sum(len(d)+2+sum(len(b)+3 for b in bs) for d,bs in g.items())
        pertn[(m,s)][0]+=ch-new
        if len(pl)/max(len(L),1)>0.8 and len(res)>2000:
            # chars per token via next-turn cache write
            ncall=c.execute("select count(*),sum(result_chars) from calls where run=? and turn=?",(run,turn)).fetchone()
            if ncall[0]==1 and (run,turn+1) in T:
                ratio.append((len(res),T[(run,turn+1)][1]-T[(run,turn)][0]))
for k in sorted(tot): print(k,'pathlist chars/run',round(pathch[k]/36 if k[1]=='shellbench' else pathch[k]/24),'share of result chars %.1f%%'%(100*pathch[k]/allch[k]),'grouped char saving/run',round(pertn[k][0]/(36 if k[1]=='shellbench' else 24)))
if ratio: print('pure path-list results: n',len(ratio),'chars/tok',round(sum(a for a,b in ratio)/sum(b for a,b in ratio),2))
