import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from writes import *
for model in ['opus','sonnet']:
    R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
    newk=collections.Counter(); ex={}
    for r in R:
        T,C=attrib(r)
        for x in C:
            cmd=x['cmd'] or ''; cmdn=norm(cmd)
            S,_=segments(x['result'])
            for s in S:
                a,f=seg_atoms(s); k=kind(s,a)
                if not k: continue
                tn=KTOOL[k]; tn=tn if isinstance(tn,tuple) else (tn,)
                if not any(t in cmd for t in tn): continue
                lines=s.split('\n')
                for p,v,i in a:
                    if classify(p,v,cmdn,k)=='new':
                        ln=len(lines[i])+1 if f=='view' else len(v)+8
                        newk[(k,p)]+=ln*x['tpc']*x['unit']; ex[(k,p)]=v[:70]
    print('==',model, 'new total %.2f%%'%(100*sum(newk.values())/tot))
    for kp,v in newk.most_common(22): print('  %.2f%%'%(100*v/tot),kp,'|',ex[kp])
