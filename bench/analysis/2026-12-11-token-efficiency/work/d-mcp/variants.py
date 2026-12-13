# Size write-result designs on every Shellmode AB write invocation (E1+E2, 48 runs/model).
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from writes import *
TS=re.compile(r'^\d{4}-\d\d-\d\dT\d\d:\d\d|^\d{13}$|^\d{10}\.\d+$')
def flags(cmd): return set(re.findall(r'--([A-Za-z_]+)',cmd))
def ack(tool,a,cmd,cmdn):
    seen=set(); ids=[]; changed=[]
    fl={f.lower().replace('_','') for f in flags(cmd)}
    for p,v,i in a:
        cl=classify(p,v,cmdn,tool); leaf=p.split('.')[-1]
        if cl=='id' and v not in seen and len(ids)<3: seen.add(v); ids.append(f'{leaf}={v}')
        elif cl=='new' and leaf.lower().replace('_','') in fl and not TS.match(v): changed.append(f'{leaf}={v[:60]}')
    s='ok '+KTOOL_NAME(tool)+' '+' '.join(ids)
    if changed: s+='\n  differs from sent: '+', '.join(changed[:4])
    return s+'\n'
def KTOOL_NAME(k):
    t=KTOOL[k]; return t[0] if isinstance(t,tuple) else t
def variant_len(s,a,f,tool,cmd,cmdn,mode):
    if mode=='quiet': return 0
    if mode=='ack': return len(ack(tool,a,cmd,cmdn))
    lines=s.split('\n'); drop=set(); keepline=collections.defaultdict(bool)
    cls={}
    for p,v,i in a:
        cl=classify(p,v,cmdn,tool)
        keep = cl in('id','new') if mode=='W1' else (cl=='id' or (cl=='new' and len(v)<=60 and not TS.match(v) and '.' not in p.split('.',1)[-1]))
        if keep: keepline[i]=True
        else: drop.add(i)
    if f=='raw':
        # rebuild as view of kept atoms: key: value per kept atom
        return sum(len(p.split('.')[-1])+len(v)+4 for p,v,i in a if (classify(p,v,cmdn,tool) in('id','new') if mode=='W1' else (classify(p,v,cmdn,tool)=='id' or (classify(p,v,cmdn,tool)=='new' and len(v)<=60 and not TS.match(v)))))
    return sum(len(l)+1 for j,l in enumerate(lines) if keepline[j] or j not in drop and j not in {i for _,_,i in a})
MODES=['W1','W2','ack','quiet']
if __name__=='__main__':
    for model in ['opus','sonnet']:
        R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
        base=0; sav=collections.Counter(); bykind=collections.defaultdict(lambda: collections.Counter()); shown=0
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
                    L=len(s)+1; u=x['tpc']*x['unit']; base+=L*u; bykind[k]['base']+=L*u; bykind[k]['n']+=1
                    for m in MODES:
                        nl=min(L,variant_len(s,a,f,k,cmd,cmdn,m)); sav[m]+=(L-nl)*u; bykind[k][m]+=(L-nl)*u
                    if shown<4 and model=='opus' and k in('gmail_send','helpscout_update','jira_create','sheets_row_write') and bykind[k]['n']==1:
                        shown+=1; print('---',k,'\n'+ack(k,a,cmd,cmdn))
        print('=====',model,'write result $%.4f/run %.2f%%'%(base/len(R),100*base/tot))
        for m in MODES: print('  %-6s saves $%.4f/run = %.2f%%'%(m,sav[m]/len(R),100*sav[m]/tot))
        for k,d in sorted(bykind.items(),key=lambda kv:-kv[1]['base']): print('   %-18s n=%3d base %.2f%%  W1 %.2f W2 %.2f ack %.2f'%(k,d['n'],100*d['base']/tot,100*d['W1']/tot,100*d['W2']/tot,100*d['ack']/tot))
