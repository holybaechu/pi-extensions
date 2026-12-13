# Wall-clock decomposition per arm (Opus/Sonnet SWE): agent_sec = model_ms + tool_ms + rest; per-call overhead for quick calls.
import sqlite3,statistics as S
from collections import defaultdict
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs={r[0]:r for r in c.execute("select id,model,arm,task,agent_sec,status from runs where source='swe-rebench' and exp not like '%direct'")}
mm=defaultdict(float); tm=defaultdict(float); nlong=defaultdict(int); quick=defaultdict(list)
for run,ms in c.execute("select run,model_ms from turns"):
    if run in runs: mm[run]+=(ms or 0)/1000
for run,ms,tool,cmd in c.execute("select run,tool_ms,tool,cmd from calls"):
    if run in runs:
        tm[run]+=(ms or 0)/1000
        if ms and ms>120000: nlong[run]+=1
        if tool=='bash' and cmd and ms is not None and ms<2000 and cmd.lstrip().startswith(('cd ','cat ','grep ','sed -n','ls ')) and 'mvn' not in cmd and 'cargo' not in cmd:
            quick[(runs[run][1],runs[run][2])].append(ms)
for m in ('opus','sonnet'):
    print('==',m)
    for arm in ('candidate','default','codemode'):
        rs=[r for r in runs.values() if r[1]==m and r[2]==arm and r[0]!=187]
        ag=[r[4] for r in rs]; mo=[mm[r[0]] for r in rs]; to=[tm[r[0]] for r in rs]; rest=[r[4]-mm[r[0]]-tm[r[0]] for r in rs]
        q=quick[(m,arm)]
        print(arm,len(rs),'agent mean',round(S.mean(ag)),'model',round(S.mean(mo)),'tool',round(S.mean(to)),'rest',round(S.mean(rest)),'| long calls/run',round(sum(nlong[r[0]] for r in rs)/len(rs),2),'| quick-call ms median',S.median(q) if q else None,'n',len(q))
    # per task medians
    tasks=sorted({r[3] for r in runs.values()})
    for t in tasks:
        line=[]
        for arm in ('candidate','default','codemode'):
            rs=[r for r in runs.values() if r[1]==m and r[2]==arm and r[3]==t]
            line.append((round(S.median([r[4] for r in rs])),round(S.median([tm[r[0]] for r in rs])),round(S.median([mm[r[0]] for r in rs])),sum(nlong[r[0]] for r in rs)))
        print('  ',t[:22],'agent/tool/model/nlong cand',line[0],'def',line[1],'cm',line[2])
