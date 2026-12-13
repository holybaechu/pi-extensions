import sqlite3,re,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
tot=collections.Counter();leak=collections.Counter();ncalls=collections.Counter();runs=collections.defaultdict(set);ex={}
grepcalls=collections.Counter()
for rid,model,cmd,res,rc in c.execute("select r.id,r.model,k.cmd,k.result,k.result_chars from calls k join runs r on r.id=k.run where r.source='automationbench' and r.arm='candidate'"):
    tot[model]+=rc or 0
    if re.search(r'shellmode[^|;\n]*\|\s*grep',cmd or ''): grepcalls[model]+=1
    jl=[l for l in (res or '').split('\n') if re.search(r'\{"(success|error|rows|messages|records|result)"',l)]
    if jl:
        ch=sum(len(l)+1 for l in jl)
        leak[model]+=ch;ncalls[model]+=1;runs[model].add(rid)
        ex.setdefault(model,[]).append((rid,ch,cmd[:160].replace('\n',' ')))
for m in tot:
    print(m,'total result chars',tot[m],'json-line chars',leak[m],round(100*leak[m]/tot[m],2),'% calls',ncalls[m],'runs',len(runs[m]),'shellmode|grep calls',grepcalls[m])
for m in ex:
    for e in sorted(ex[m],key=lambda x:-x[1])[:14]:print(m,e)
