# Joint, non-overlapping replay of the deterministic result-side changes on Shellmode AB runs (E1+E2):
# write ack (W), whole-result repeat reference (Rp), envelope drop (E), dead shared-column drop (Sd), list compaction (L).
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from variants import *
from reads import ENV,SHARED,compact_list_line
REF=80
def run_model(model,where=CAND):
    R=runs(where+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
    s=collections.Counter(); per_run={}
    for r in R:
        T,C=attrib(r); seen=set(); before=0
        rs=collections.Counter()
        for x in C:
            u=x['tpc']*x['unit']; res=x['result'] or ''; cmd=x['cmd'] or ''; cmdn=norm(cmd)
            if 'zapier --list' in cmd:
                for l in res.split('\n'):
                    if re.match(r'^\s*[a-z_]+ ',l) and '--' in l: rs['L']+=(len(l)-len(compact_list_line(l)))*u
            S,_=segments(res)
            for sg in S:
                L=len(sg)+1; a,f=seg_atoms(sg); k=kind(sg,a)
                if k:
                    tn=KTOOL[k]; tn=tn if isinstance(tn,tuple) else (tn,)
                    if any(t in cmd for t in tn):
                        rs['W']+=max(0,L-variant_len(sg,a,f,k,cmd,cmdn,'ack'))*u; seen.add(sg.strip()); continue
                key=sg.strip()
                if len(key)>REF and key in seen: rs['Rp']+=(L-REF)*u; continue
                seen.add(key)
                for l in sg.split('\n'):
                    if ENV.match(l): rs['E']+=(len(l)+1)*u
                    m=SHARED.search(l)
                    if m:
                        parts=re.split(r', (?=\w[\w."]*=)',m.group(1))
                        rs['Sd']+=sum(len(p)+2 for p in parts if re.search(r'=(false|null|""|\[\]|\{\})$',p))*u
        per_run[r['id']]=(r,rs)
        s+=rs
    return R,tot,s,per_run
if __name__=='__main__':
    for model in ['opus','sonnet']:
        R,tot,s,per=run_model(model)
        print('==',model,'runs',len(R))
        for k in ['W','Rp','E','Sd','L']: print('  %-3s %.2f%%'%(k,100*s[k]/tot))
        print('  sum %.2f%%'%(100*sum(s.values())/tot))
        # by experiment and by task
        for exp in sorted(set(r['exp'] for r in R)):
            rr=[per[r['id']] for r in R if r['exp']==exp]; t=sum(r['cost'] for r,_ in rr)
            print('   %-36s %.2f%%'%(exp,100*sum(sum(v.values()) for _,v in rr)/t))
        tasks=sorted(set(r['task'] for r in R))
        for tk in tasks:
            rr=[per[r['id']] for r in R if r['task']==tk]; t=sum(r['cost'] for r,_ in rr)
            print('   %-20s W %.1f Rp %.1f E %.1f L %.1f'%(tk[:20],*[100*sum(v[k] for _,v in rr)/t for k in ['W','Rp','E','L']]))
