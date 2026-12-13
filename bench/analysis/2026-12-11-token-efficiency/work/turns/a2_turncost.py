import pickle, statistics as st
from collections import defaultdict
runs, T = pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
P = {'opus':dict(out=20e-6,w=5e-6,r=0.2e-6),'sonnet':dict(out=10e-6,w=2.5e-6,r=0.1e-6)}
def ols(X,y):
    # normal equations small
    n=len(X[0]); A=[[sum(x[i]*x[j] for x in X) for j in range(n)] for i in range(n)]; b=[sum(x[i]*yy for x,yy in zip(X,y)) for i in range(n)]
    # gauss
    for i in range(n):
        p=A[i][i]
        for j in range(i+1,n):
            f=A[j][i]/p
            for k in range(i,n): A[j][k]-=f*A[i][k]
            b[j]-=f*b[i]
    x=[0]*n
    for i in range(n-1,-1,-1): x[i]=(b[i]-sum(A[i][k]*x[k] for k in range(i+1,n)))/A[i][i]
    return x
for model in ('opus','sonnet'):
    rs=[r for r in runs.values() if r['model']==model and r['source']!='automationbench' and 'direct' not in r['exp']]
    X=[];y=[];Xw=[];yw=[]
    for r in rs:
        ts=T[r['id']]
        for i,t in enumerate(ts):
            if t['calls']:
                X.append([1,t['call_ch'],t['think_ch'],t['text_ch'], len(t['calls'])]); y.append(t['output'])
            if i>0:
                p=ts[i-1]; Xw.append([1,p['output'],sum(c['res_ch'] for c in p['calls']),len(p['calls'])]); yw.append(t['cwrite'])
    co=ols(X,y); cw=ols(Xw,yw)
    print(model,'output tok = %.1f + %.3f*call_ch + %.3f*think_ch + %.3f*text_ch + %.1f*ncalls'%tuple(co))
    print(model,'cache_write tok = %.1f + %.3f*prev_out + %.4f*prev_result_ch + %.1f*prev_ncalls'%tuple(cw))
    for src in ('swe-rebench','shellbench'):
      for arm in ('candidate','default','codemode'):
        rr=[r for r in rs if r['source']==src and r['arm']==arm]
        reads=[]; byq=defaultdict(list); think=[]; outs=[]
        for r in rr:
            ts=T[r['id']]; n=len(ts)
            for i,t in enumerate(ts):
                if i==0: continue
                reads.append(t['cread']); byq[min(3,int(4*i/n))].append(t['cread']); think.append(t['think_ch']); outs.append(t['output'])
        pr=P[model]
        fixed_out=co[0]+co[4]  # one call
        val_lo=st.mean(reads)*pr['r'] + fixed_out*pr['out'] + (cw[0]+cw[3])*pr['w']
        val_think=st.mean(think)*co[2]*pr['out']
        last_q=st.mean(byq[3])*pr['r']+fixed_out*pr['out']+(cw[0]+cw[3])*pr['w']
        runcost=st.mean(r['cost'] for r in rr)
        print(f'  {src:11} {arm:9} ctx/turn {st.mean(reads):7.0f} tok (q1..q4 '+' '.join('%.0f'%st.mean(byq[q]) for q in range(4))+f') read$ {st.mean(reads)*pr["r"]:.4f} fixedout$ {fixed_out*pr["out"]:.4f} fixedwrite$ {(cw[0]+cw[3])*pr["w"]:.4f} => removed-turn$ {val_lo:.4f} ({100*val_lo/runcost:.1f}% of run) last-quarter$ {last_q:.4f}; +thinking/turn$ {val_think:.4f}; mean turn$ {runcost/st.mean(r["turns"] for r in rr):.4f}')
