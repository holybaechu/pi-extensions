# Repeated fetches (same tool+flags earlier in run) and repeated result lines (line >=25 chars seen in an earlier result in the run)
import sys,shlex; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from phases import *
def invocations(cmd):
    out=[]
    for seg in re.split(r'[;&|\n]+',cmd or ''):
        m=re.search(r'shellmode\s+(?:--json\s+)?zapier\s+(?:--json\s+)?([a-z_]+)(.*)',seg)
        if not m: continue
        try: toks=shlex.split(m.group(2))
        except Exception: toks=m.group(2).split()
        fl={}; k=None
        for t in toks:
            if t.startswith('--'):
                if '=' in t: a,b=t[2:].split('=',1); fl[a]=b; k=None
                else: k=t[2:]; fl[k]=True
            elif k: fl[k]=t; k=None
        if any('$' in str(v) for v in fl.values()): continue
        out.append((m.group(1),tuple(sorted(fl.items()))))
    return out
if __name__=='__main__':
    R=runs(c)
    for model in ['opus','sonnet']:
        print('=====',model)
        for arm,e2 in [('candidate',None),('default',0),('codemode',0),('direct',1)]:
            rs=[r for r in R if r['model']==model and r['arm']==arm and (e2 is None or r['exp'].endswith('direct')==bool(e2))]
            tot=sum(r['cost'] for r in rs); dupl=0; dupcost=0; ninv=0; ndup=0; examples=[]
            for r in rs:
                T,C=percall(r); seen=set(); inv_seen=collections.Counter()
                for x in C:
                    res=x['result'] or ''
                    if x['result_chars'] and x['rtok']:
                        unit=x['rcost']/x['result_chars']
                        d=0
                        for l in res.split('\n'):
                            s=l.strip()
                            if len(s)>=25:
                                if s in seen: d+=len(l)+1
                        dupl+=d; dupcost+=d*unit
                        for l in res.split('\n'):
                            if len(l.strip())>=25: seen.add(l.strip())
                    if arm=='candidate':
                        for inv in invocations(x['cmd']):
                            ninv+=1
                            if inv in inv_seen: ndup+=1; examples.append((r['id'],x['turn'],inv[0]))
                            inv_seen[inv]+=1
            print('%-10s repeated-line cost $%.4f/run = %.1f%%  | exact repeat invocations %d of %d'%(arm,dupcost/len(rs),100*dupcost/tot,ndup,ninv), examples[:8])
