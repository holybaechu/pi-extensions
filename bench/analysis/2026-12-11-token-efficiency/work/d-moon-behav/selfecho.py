import sys;sys.path.insert(0,'.')
from callcost import *
CPT={'swe-rebench':2.6,'shellbench':2.25}
def norm(l): return re.sub(r"^\s*(\d+[:-]|[+-]\s?)?","",l).strip()
for src in ['swe-rebench','shellbench']:
  for m in ['opus','sonnet']:
    for arm in ['candidate','default']:
      tot=0; save=0; savediff=0; nres=0
      for r in runs:
        R=runs[r]
        if R['source']!=src or R['model']!=m or R['arm']!=arm: continue
        tot+=R['cost']; p=P[m]; n=len(T[r])
        written=set()
        for i,t in enumerate(T[r]):
            cl=C.get((r,t['idx']),[])
            for c in cl:
                res=c['res'] or ''
                L=res.split('\n'); flags=[len(norm(x))>=20 and norm(x) in written for x in L]
                # runs of >=3
                k=0; chars=0
                while k<len(L):
                    if flags[k]:
                        j=k
                        while j<len(L) and flags[j]: j+=1
                        if j-k>=3: chars+=sum(len(L[q])+1 for q in range(k,j))
                        k=j
                    else: k+=1
                if chars:
                    tok=chars/CPT[src]; val=tok*(p['w']+p['r']*max(0,n-i-2))/1e6
                    save+=val
                    if re.search(r"git (diff|show)",c['cmd'] or ''): savediff+=val
            for c in cl:
                a=c['cmd'] or ''
                if c['tool'] in('edit','write'):
                    try:
                        j=json.loads(c['args']); a=json.dumps(j)
                        a=(j.get('content') or '')+'\n'+'\n'.join(e.get('newText','') for e in j.get('edits',[]) or [])
                    except Exception: pass
                for x in a.split('\n'):
                    if len(norm(x))>=20: written.add(norm(x))
      print(src,m,arm,'self-echo (>=3 line runs) %.2f%% of cost; in git diff/show %.2f%%'%(100*save/tot,100*savediff/tot))
