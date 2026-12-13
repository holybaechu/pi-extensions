# Calls whose only shellmode invocation (possibly in a loop) is piped to head/grep/tail/cut without --json:
# apply the filter per output segment (view lines ~ record lines of record-per-line JSON).
import sys,subprocess; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from seg import *
P=re.compile(r'shellmode\s+(--json\s+)?zapier\s+([a-z]\w+)[^|\n;&]*\|\s*((?:head|grep|tail|cut)\b[^\n;&|]*)')
ALL=re.compile(r'shellmode\s+(?:--json\s+)?zapier\s+[a-z]\w+')
def apply(f,text):
    try: return subprocess.run(['bash','-c',f],input=text,capture_output=True,text=True,timeout=10).stdout
    except Exception: return text
WR=re.compile(r'send|create|update|add_row|add_to')
for model in ['opus','sonnet']:
    R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
    sav=collections.Counter(); n=collections.Counter()
    for r in R:
        T,C=attrib(r)
        for x in C:
            cmd=x['cmd'] or ''
            ms=P.findall(cmd); allm=ALL.findall(cmd)
            if len(ms)!=1 or len(allm)!=1 or ms[0][0]: continue
            tool,f=ms[0][1],ms[0][2].strip()
            if '$' in f: continue
            segs,noise=segments(x['result'])
            if not segs: continue
            body='\n'.join(segs)+'\n'
            out=''.join(apply(f,s+'\n') for s in segs)
            k='write' if WR.search(tool) else 'read'
            d=max(0,len(body)-len(out)); sav[k]+=d*x['tpc']*x['unit']; n[k]+=1
    print(model,'eligible calls',dict(n),'saving read %.2f%% write %.2f%%'%(100*sav['read']/tot,100*sav['write']/tot))
