# Replay: plain file views (no build/test/edit in the command) get a 24 KiB budget and no 256-line limit.
# Cost added: the extra characters shown (estimated: omitted lines x mean shown line length), written once and read on every later turn.
# Saving: the re-read turn(s) A(t') that followed the cut (gross, as measured in mech.py), only if the full output fits 24 KiB.
import sqlite3, re, statistics as st
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
EDIT=re.compile(r"sed -i|perl -0?pi|python3? - <<|cat >|tee |node -e|node - <<")
TEST=re.compile(r"mvnw?|gradlew?|go (test|build|vet)|pytest|cargo |pnpm|npm |npx |tsc |make ")
VIEW=re.compile(r"\b(sed -n|cat|head|tail|nl|awk)\b")
for name,db,ho in [('ho','D:/Projects/epsilon/.audit/edge3/heldout.db',1),('cf','D:/Projects/epsilon/.audit/edge3/edge3.db',0)]:
  c=sqlite3.connect('file:'+db+'?mode=ro',uri=True)
  for src in ['swe-rebench','shellbench']:
    runs={r[0]:r[1:] for r in c.execute("select id,model,task,cost+(case when ? then c_warm else 0 end) from runs where source=? and arm='candidate'",(ho,src))}
    T={};C={}
    for r in c.execute("select run,idx,c_output,c_write,c_read from turns order by run,idx"):
        if r[0] in runs: T.setdefault(r[0],[]).append(r)
    for r in c.execute("select run,turn,cmd,result,result_chars from calls"):
        if r[0] in runs: C.setdefault(r[0],{}).setdefault(r[1],[]).append(r)
    agg={}
    for rid,(model,task,cost) in runs.items():
        ts=T[rid]; n=len(ts); po,pw,pr=P[model]
        A=[ts[i][2]+(ts[i+1][3]+ts[i+1][4] if i+1<n else 0) for i in range(n)]
        cl=C.get(rid,{}); add=sav=0; ev=fit=0; used=set()
        for i in range(n):
            for x in cl.get(i,[]):
                res=x[3] or ''; cmd=x[2] or ''
                m=re.search(r"\[\.\.\. (\d+) lines omitted",res)
                if not m: continue
                ev+=1
                if not VIEW.search(cmd) or EDIT.search(cmd) or TEST.search(cmd) or not re.search(r'\.(java|go|rs|tsx?|jsx?|py|kt|c|cc|cpp|h|rb|cs|scala)(?![A-Za-z])',cmd): continue
                shown=res.split('\n'); L=len(shown); mean=len(res)/max(L,1)
                full=len(res)+int(m.group(1))*mean
                if full>24576: continue
                fit+=1
                extra=full-len(res); rest=n-i-1
                add+=extra/2.6*(pw+pr*rest)/1e6
                files={f.split('/')[-1] for f in re.findall(r"[\w./-]+\.\w{1,6}",cmd)}; files={f for f in files if len(f)>4}
                for j in range(i+1,min(i+4,n)):
                    if j in used: continue
                    if any(VIEW.search(y[2] or '') and not EDIT.search(y[2] or '') and any(f in (y[2] or '') for f in files) for y in cl.get(j,[])):
                        used.add(j); sav+=A[j]; break
        agg.setdefault(model,{}).setdefault(task,[]).append((ev,fit,add,sav,cost))
    for model,d in agg.items():
        f=lambda k: st.mean(st.mean(x[k] for x in v) for v in d.values())
        net=f(3)-f(2)
        print(f"{name} {src:11} {model:6} cuts/run {f(0):.2f} viewcuts<=24K {f(1):.2f} added ${f(2):.4f} saved ${f(3):.4f} net ${net:+.4f} = {100*net/f(4):+.1f}% (gross re-read turns, so upper bound)")
