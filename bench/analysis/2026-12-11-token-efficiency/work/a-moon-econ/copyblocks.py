# Own replay for P2: how much of what the model types as call arguments is a contiguous block
# (>= K consecutive lines, each >= 1 char after strip) copied verbatim from an earlier result in the same run.
# Only such blocks can be produced by `sed -n A,Bp`/cp instead of retyping. Priced at output price + carry.
import sqlite3,sys,re,collections
K=int(sys.argv[1]) if len(sys.argv)>1 else 8
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
CPT=2.5  # chars per output token for code (guess; checked below)
def norm(l): return l.strip()
out=collections.defaultdict(lambda: collections.Counter())
ex=[]
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    runs=c.execute("select id,cost,turns from runs where arm='candidate' and model=? and source=? and exp not like '%direct'",(model,src)).fetchall()
    tot=sum(r[1] for r in runs); gross=0; nblk=0; blkchars=0; argchars=0
    for rid,cost,nt in runs:
      seen=set()
      calls=c.execute("select turn,idx,cmd,args_json,result from calls where run=? order by turn,idx",(rid,)).fetchall()
      byturn=collections.defaultdict(list)
      for t,i,cmd,aj,res in calls: byturn[t].append((cmd or aj or '',res or ''))
      for t in sorted(byturn):
        for cmd,res in byturn[t]:
          argchars+=len(cmd)
          lines=cmd.split('\n'); run=[]
          def flush(run):
            global gross,nblk,blkchars
            nonblank=[x for x in run if norm(x)]
            if len(nonblank)>=K and sum(len(norm(x)) for x in nonblank)>=200:
              ch=sum(len(x)+1 for x in run)
              later=max(nt-1-t,0)
              o,w,r=P[model]
              tok=ch/CPT
              gross_=tok*(o+w+r*later)/1e6 - 60/CPT*o/1e6  # minus a sed command
              return ch,gross_
            return 0,0
          for ln in lines:
            if norm(ln)=='' and run: run.append(ln); continue
            if norm(ln) in seen and len(norm(ln))>0: run.append(ln)
            else:
              ch,g=flush(run)
              if ch: nblk+=1; blkchars+=ch; gross+=g; ex.append((model,src,rid,t,ch))
              run=[]
          ch,g=flush(run)
          if ch: nblk+=1; blkchars+=ch; gross+=g; ex.append((model,src,rid,t,ch))
        for cmd,res in byturn[t]:
          for ln in res.split('\n'):
            s=norm(ln)
            if s: seen.add(s)
    print(f"{model} {src} runs={len(runs)} K={K} blocks={nblk} blockchars={blkchars} of argchars={argchars} ({100*blkchars/max(argchars,1):.1f}%) gross={100*gross/tot:.2f}% of cost")
ex.sort(key=lambda x:-x[4])
print('largest blocks',ex[:12])
