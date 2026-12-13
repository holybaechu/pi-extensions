# Simulate record-per-line JSON for single-invocation calls piped to head/grep/tail/cut: apply the filter to the view lines.
import sys,subprocess; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from lib import *
PIPE=re.compile(r'^\s*shellmode\s+zapier\s+[a-z]\w+[^|\n;&]*\|\s*((?:head|grep|tail)[^\n;&|]*)\s*$')
def apply(f,text):
    try: return subprocess.run(['bash','-c',f],input=text,capture_output=True,text=True,timeout=10).stdout
    except Exception: return text
for model in ['opus','sonnet']:
    R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
    sav=0; n=0; big=0; ex=[]
    for r in R:
        T,C=attrib(r)
        for x in C:
            cmd=(x['cmd'] or '').strip()
            lines=[l for l in cmd.split('\n') if l.strip()]
            if len(lines)!=1: continue
            m=PIPE.match(lines[0])
            if not m: continue
            n+=1; res=x['result'] or ''
            out=apply(m.group(1),res)
            d=max(0,len(res)-len(out)); sav+=d*x['tpc']*x['unit']
            if d>300: big+=1; ex.append((r['id'],x['turn'],m.group(1)[:40],len(res),len(out)))
    print(model,'single-invocation piped calls',n,'cut >300 chars',big,'saving %.2f%%'%(100*sav/tot))
    for e in ex[:8]: print('   ',e)
