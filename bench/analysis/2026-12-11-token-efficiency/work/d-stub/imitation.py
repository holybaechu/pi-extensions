# Repository evidence on imitation: do model-written bodies (any arm, all sources) contain elision or marker-like text?
import sqlite3,re,sys,collections
exec(open('D:/Projects/epsilon/.audit/edge3/work/d-stub/replay.py').read().split("runs=c.execute")[0])
PAT=re.compile(r"\[\.\.\. ?\d+ lines? (of the view )?omitted|lines? omitted|\.\.\. ?\(?(rest|remainder)[^\n]{0,30}(unchanged|same|omitted)|// \.\.\. ?(existing|rest|unchanged)|# \.\.\. ?(existing|rest|unchanged)|\(unchanged\)|\[truncated\]|<truncated|\[wrote \d+|content (omitted|elided)",re.I)
rows=c.execute("select r.model,r.arm,r.source,c.run,c.turn,c.cmd,c.args_json,c.result from calls c join runs r on r.id=c.run").fetchall()
cnt=collections.Counter(); tot=collections.Counter(); ex=[]
for m,arm,src,run,t,cmd,aj,res in rows:
    text=aj or ''
    tot[(m,arm)]+=1
    mm=PAT.search(text)
    if mm:
        # was the marker shown earlier in a result? (copying a cap marker)
        cnt[(m,arm)]+=1; ex.append((m,arm,src,run,t,text[max(0,mm.start()-80):mm.end()+40].replace('\n','|')))
# also: how many results carried the cap marker (model saw markers)
seen=collections.Counter()
for m,arm,src,run,t,cmd,aj,res in rows:
    if res and re.search(r"\[\.\.\. \d+ lines? (of the view )?omitted",res): seen[(m,arm)]+=1
for k in sorted(tot): print(k,'calls',tot[k],'args with elision/marker text',cnt[k],'results with cap marker',seen[k])
for e in ex[:40]: print(e)
