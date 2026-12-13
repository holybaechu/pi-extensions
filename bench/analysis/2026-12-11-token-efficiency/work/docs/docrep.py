import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
cost=collections.Counter()
for r in R.values(): cost[(r[1],r[2])]+=r[5]
H=re.compile(r'^\s*(?:={2,}|-{2,}|#{2,})\s*(\S.*?\.(pdf|xlsx|docx))\s*(?:={2,})?\s*$',re.I)
A=collections.Counter()
seen=collections.defaultdict(set)
for run,turn,res in c.execute("select c.run,c.turn,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct' order by c.run,c.turn,c.idx"):
    i,m,arm,task,st,cst,nt=R[run]; w=char_cost(m,nt,turn)
    cur=None; curseen=set()
    for l in (res or '').split('\n'):
        mm=H.match(l)
        if mm:
            cur=os.path.basename(mm.group(1)) if False else mm.group(1).split('/')[-1]
            rep=cur in seen[run]; curseen.add(cur); A[(m,arm,'blocks')]+=1; A[(m,arm,'rep_blocks')]+=rep; continue
        if line_class(l)=='hdr': cur=None; continue
        if cur and cur in seen[run]: A[(m,arm,'rep$')]+=(len(l)+1)*w
        if cur: A[(m,arm,'doc$')]+=(len(l)+1)*w
    seen[run]|=curseen
for k in sorted(cost):
    g=lambda x:A[k+(x,)]
    print(k,'pdf/xlsx/docx blocks %d repeated %d; doc content %.1f%%, repeated %.2f%%'%(g('blocks'),g('rep_blocks'),100*g('doc$')/cost[k],100*g('rep$')/cost[k]))
