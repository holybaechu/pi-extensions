import sqlite3,re,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
nt={r:t for r,t in c.execute("select id,turns from runs")}
cost=collections.Counter()
for m,s in c.execute("select model,sum(cost) from runs where source='automationbench' and arm='candidate' group by model"):cost[m]=s
P={'opus':(5,0.2),'sonnet':(2.5,0.1)}
agg=collections.defaultdict(lambda:[0,0,0.0,set()])
for rid,model,turn,cmd,res in c.execute("select r.id,r.model,k.turn,k.cmd,k.result from calls k join runs r on r.id=k.run where r.source='automationbench' and r.arm='candidate'"):
    jl=[l for l in (res or '').split('\n') if re.search(r'\{"(success|error|rows|messages|records|result)"',l)]
    if not jl: continue
    ch=sum(len(l)+1 for l in jl)
    cm=cmd or ''
    if re.search(r'--json',cm): k='explicit --json'
    elif re.search(r'shellmode[^\n;]*\|\s*grep',cm) or re.search(r'grep',cm) and '$(' in cm: k='grep pipe/$()'
    elif re.search(r'(?<![&>])&(?![&>])\s*(\n|$|;|done|\})',cm) or re.search(r'\s&\s*\n',cm): k='background &'
    elif '$(' in cm or re.search(r'\|\s*(head|cut|sed|awk)',cm): k='other pipe/$()'
    else: k='other'
    tok=ch/2.4; w,rd=P[model]; later=max(nt[rid]-turn-1,0)
    usd=tok*w/1e6+tok*rd/1e6*later
    a=agg[(model,k)];a[0]+=1;a[1]+=ch;a[2]+=usd;a[3].add(rid)
for (m,k),a in sorted(agg.items()):
    print(m,k,'calls',a[0],'runs',len(a[3]),'chars',a[1],'usd %.3f'%a[2],'%% of cand AB cost %.2f'%(100*a[2]/cost[m]))
print(cost)
