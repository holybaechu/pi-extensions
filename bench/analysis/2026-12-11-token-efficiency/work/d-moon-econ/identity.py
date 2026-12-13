# Cost identity of the Shellmode arm per model x source, by what the tokens are, using exact per-turn usage.
# request j: write_j = output_{j-1} (written back, incl. thinking) + results_{j-1} (+tool_addition etc.)
import sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
FIT={'opus':dict(th=0.813,arg=0.402,txt=0.383),'sonnet':dict(th=0.682,arg=0.409,txt=0.407)}
c=con()
A=collections.defaultdict(lambda: collections.defaultdict(float))
for rid,model,src,task,st,cost,nt in runs(c):
    p=P[model]; f=FIT[model]; T=turns(c,rid); n=len(T); g=A[(model,src)]; g['runs']+=1; g['cost']+=cost
    for j,t in enumerate(T):
        idx,inp,out,cr,cw,tc,co,crd,cwr,ncalls,stop,thc,txc,cac,text=t
        g['input']+=inp*p['i']/1e6
        # output split
        th=thc*f['th']; ar=cac*f['arg']; tx=txc*f['txt']
        sm=th+ar+tx
        if sm>out: th,ar,tx=th*out/sm,ar*out/sm,tx*out/sm
        fr=max(0,out-th-ar-tx)
        Lc=n-1-j
        if Lc>=1:
            g['carry_think']+=0.9*th*(p['w']+p['r']*(Lc-1))/1e6; g['carry_args']+=ar*(p['w']+p['r']*(Lc-1))/1e6; g['carry_frame']+=fr*(p['w']+p['r']*(Lc-1))/1e6
        last=(j==n-1)
        g['out_think']+=th*p['out']/1e6; g['out_args']+=ar*p['out']/1e6; g['out_frame']+=fr*p['out']/1e6
        g['out_final' if last else 'out_text']+=tx*p['out']/1e6
        L=n-1-j  # later requests that read what this request wrote
        if j==0:
            g['w_first']+=cw*p['w']/1e6; g['r_first_self']+=cr*p['r']/1e6
            g['r_first']+=(cr+cw)*p['r']*L/1e6   # first request re-read on every later request
        else:
            po=T[j-1][2]; res=max(0,cw-po); own=cw-res
            g['w_own']+=own*p['w']/1e6; g['w_res']+=res*p['w']/1e6
            g['r_own']+=own*p['r']*L/1e6; g['r_res']+=res*p['r']*L/1e6
            if last: g['last_write']+=cw*p['w']/1e6
for key in sorted(A):
    g=A[key]; C=g['cost']
    pc=lambda k: 100*g[k]/C
    tot=sum(g[k] for k in g if k not in ('runs','cost','r_first_self'))+g['r_first_self']
    print(key,'runs',int(g['runs']),'$/run %.4f'%(C/g['runs']),'check %.3f'%(tot/C))
    print('  OUTPUT think %.1f args %.1f frame %.1f final-text %.1f interim-text %.1f'%(pc('out_think'),pc('out_args'),pc('out_frame'),pc('out_final'),pc('out_text')))
    print('  WRITE first-request %.1f results %.1f own-output-written-back %.1f (of which last request %.1f)'%(pc('w_first'),pc('w_res'),pc('w_own'),pc('last_write')))
    print('  CARRY think %.1f args %.1f frame %.1f'%(pc('carry_think'),pc('carry_args'),pc('carry_frame')))
    print('  READ first-request %.1f results %.1f own-output %.1f  | uncached input %.2f'%(pc('r_first')+pc('r_first_self'),pc('r_res'),pc('r_own'),pc('input')))
