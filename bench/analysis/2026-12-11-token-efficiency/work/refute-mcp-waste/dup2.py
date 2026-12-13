import sys,re,collections;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-mcp-waste')
from lib2 import *
for model in ['opus','sonnet']:
    R=runs(model,'candidate');tot=sum(x[1] for x in R)
    dc=0;drive=0;top=collections.Counter();exact=0;ninv=0;tk=collections.Counter()
    for rid,cost,_,_,task,_ in R:
        nt=c.execute("select count(*) from turns where run=?",(rid,)).fetchone()[0]
        seen=set();cmds=set()
        for turn,cmd,res in c.execute("select turn,cmd,result from calls where run=? order by turn,idx",(rid,)):
            for inv in re.findall(r'shellmode\s+zapier\s+[^\n;&|]+',cmd or ''):
                ninv+=1; k=inv.strip()
                if k in cmds: exact+=1
                cmds.add(k)
            ch=0
            new=set()
            for l in (res or '').split('\n'):
                s=l.strip()
                if len(s)>=25:
                    if s in seen: ch+=len(l)+1; top[s[:60]]+=1
                    new.add(s)
            seen|=new
            cst=result_cost(model,ch,turn,nt); dc+=cst; tk[task]+=cst
    print(model,'repeated lines $%.3f = %.1f%%'%(dc,100*dc/tot),'exact repeat inv %d/%d'%(exact,ninv))
    print(' ',[(t,round(v,3)) for t,v in tk.most_common(4)])
    print(' ',top.most_common(6))
