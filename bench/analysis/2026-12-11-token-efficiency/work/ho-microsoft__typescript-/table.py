import sys,collections,statistics as st
sys.path.insert(0,'.')
from decomp import decompose,c
OV={52:{8:'edit',9:'deadend'},126:{14:'edit',15:'deadend',16:'deadend',17:'verify',18:'verify',19:'verify',20:'verify',21:'verify',22:'verify',26:'verify',27:'test'},
    197:{7:'edit'},53:{6:'edit',7:'deadend'},268:{9:'edit'},270:{7:'edit'}}
K=['prefix','explore','edit','test','verify','deadend','final']
T=['out_args','out_think','out_text','write','read']
runs=c.execute("select id,model,arm,cost,turns,c_warm,t_output,t_write,result_chars,status from runs where task like 'microsoft__typescr%' order by model,arm,rep").fetchall()
agg=collections.defaultdict(list)
print('run m arm cost | '+' '.join(K)+' | '+' '.join(T)+' | warm')
for rid,m,arm,cost,turns,warm,to,tw,rc,stt in runs:
    _,_,kinds,out=decompose(rid,OV.get(rid))
    bk={k:sum(v for (kk,tt),v in out.items() if kk==k) for k in K}
    bt={t:sum(v for (kk,tt),v in out.items() if tt==t) for t in T}
    tot=sum(out.values())
    agg[(m,arm)].append((rid,cost,bk,bt,warm))
    print(rid,m[:2],arm[:4],f"{cost:.3f} ({tot+warm:.3f}) |",' '.join(f"{bk[k]:.3f}" for k in K),'|',' '.join(f"{bt[t]:.3f}" for t in T),f'| {warm:.4f}')
print()
for m in ('opus','sonnet'):
    for arm in ('candidate','codemode','default'):
        L=agg[(m,arm)]
        med=lambda f: st.median(f(x) for x in L)
        mean=lambda f: sum(f(x) for x in L)/len(L)
        print(m,arm,'MEAN',' '.join(f"{k}={mean(lambda x:x[2][k]):.4f}" for k in K),'|',' '.join(f"{t}={mean(lambda x:x[3][t]):.4f}" for t in T),f"warm={mean(lambda x:x[4]):.4f} tot={mean(lambda x:x[1]):.4f}")
        print(m,arm,'MED ',' '.join(f"{k}={med(lambda x:x[2][k]):.4f}" for k in K),'|',' '.join(f"{t}={med(lambda x:x[3][t]):.4f}" for t in T),f"tot={med(lambda x:x[1]):.4f}")
