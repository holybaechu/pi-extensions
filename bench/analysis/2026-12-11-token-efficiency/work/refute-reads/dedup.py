import sqlite3,collections,re
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(5e-6,0.2e-6),'sonnet':(2.5e-6,0.1e-6)}
K={'swe-rebench':2.6,'shellbench':2.25}
runs={r[0]:r[1:] for r in c.execute("select id,model,arm,source,cost from runs where exp not like '%direct' and source!='automationbench'")}
N=dict(c.execute("select run,count(*) from turns group by run"))
calls=collections.defaultdict(list)
for run,turn,idx,res in c.execute("select run,turn,idx,result from calls order by run,turn,idx"):
    if run in runs: calls[run].append((turn,res or ''))
tot=collections.Counter();rep=collections.Counter();blk=collections.defaultdict(collections.Counter);chars=collections.Counter();repch=collections.Counter()
norm=lambda l: re.sub(r'^\s*(\S+?:\d+[:-]|\d+[:-]|\s*\d+\t)','',l).strip()
for rid,(m,a,s,cost) in runs.items(): tot[(m,a,s)]+=cost
for run,L in calls.items():
    m,a,s,cost=runs[run];w,r=PR[m];n=N[run];k=K[s]
    seen=set();seenraw=set()
    for t,res in L:
        per=(w+r*max(n-t-2,0))/k
        lines=res.split('\n')
        flags=[]
        for l in lines:
            nl=norm(l)
            isrep = len(nl)>=30 and nl in seen
            flags.append(l in seenraw and len(l.strip())>0)
            if isrep: rep[(m,a,s)]+=(len(l)+1)*per; repch[(m,a,s)]+=len(l)+1
        chars[(m,a,s)]+=len(res)
        # exact blocks of >=B consecutive raw-seen lines, >=150 chars, replaced by 70 char marker
        for B in (3,5,10):
            i=0
            while i<len(lines):
                if flags[i]:
                    j=i
                    while j<len(lines) and flags[j]: j+=1
                    ch=sum(len(x)+1 for x in lines[i:j])
                    if j-i>=B and ch>=150: blk[B][(m,a,s)]+=(ch-70)*per
                    i=j
                else: i+=1
        for l in lines:
            seenraw.add(l); nl=norm(l)
            if len(nl)>=30: seen.add(nl)
for key in sorted(tot):
    print(key,'repeat-lines chars %.1f%%'%(100*repch[key]/chars[key]),'cost %.2f%%'%(100*rep[key]/tot[key]),' blocks3/5/10: '+' '.join('%.2f%%'%(100*blk[B][key]/tot[key]) for B in (3,5,10)))
