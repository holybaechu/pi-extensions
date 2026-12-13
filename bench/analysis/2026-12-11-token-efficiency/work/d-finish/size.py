# Size the termination variants under 3 accountings. All numbers % of candidate-arm cost per model x source (E1; AB also E2).
import pickle, collections
import sys; sys.path.insert(0,".")
from base import PR
rows=pickle.load(open('rows.pkl','rb'))
D=6      # output tokens for " && shellmode done"
DESC=55  # tokens added to the bash description
g=collections.defaultdict(list)
for d in rows:
    if d['arm']!='candidate': continue
    src=d['source'][:3]+('-E2' if d['exp'].endswith('direct') else '')
    g[(d['model'],src)].append(d)
res={}
for k in sorted(g):
    R=g[k]; p={x:v/1e6 for x,v in PR[k[0]].items()}; C=sum(d['cost'] for d in R); n=len(R)
    acc=collections.Counter()
    for d in R:
        # fixed cost of the description line: written once + read every later turn
        acc['desc']+=DESC*(p['w']+p['r']*(d['nturns']-1))
        if not d['fin_ok']: continue
        tot=d['f_think']+d['f_text'] or 1
        text_tok=d['f_out']*d['f_text']/tot; think_tok=d['f_out']-text_tok
        P=d['f_read']; W=d['f_write']
        acc['F']+=d['f_cost']; acc['text']+=text_tok*p['o']; acc['think']+=think_tok*p['o']
        acc['P_r']+=P*p['r']; acc['W_w']+=W*p['w']; acc['W_r']+=W*p['r']; acc['in']+=d['f_in']*p['i']
        acc['T_w']+=text_tok*p['w']; acc['d']+=D*(p['o']+p['w'])
        acc['textTok']+=text_tok; acc['n']+=1
    pc=lambda x: 100*x/C
    # per-adopted-run savings (as % of arm cost if every run adopted), summary text kept (k=1)
    bench = acc['P_r']+acc['W_w']+acc['in']+acc['think']-acc['d']/2*0  # d output only below
    bench = acc['P_r']+acc['W_w']+acc['in']+acc['think'] - D*p['o']*acc['n']
    s5    = acc['P_r']+acc['W_r']+acc['think'] - D*(p['o']+p['w'])*acc['n']
    sLate = acc['P_r']+acc['W_w']+acc['think'] - D*(p['o']+p['w'])*acc['n']
    res[k]=dict(C=C/n,F=pc(acc['F']),text=pc(acc['text']),think=pc(acc['think']),Pr=pc(acc['P_r']),Ww=pc(acc['W_w']),Wr=pc(acc['W_r']),Tw=pc(acc['T_w']),
                bench=pc(bench),s5=pc(s5),late=pc(sLate),desc=pc(acc['desc']),textTok=acc['textTok']/acc['n'])
    print(k,{a:round(b,2) for a,b in res[k].items()})
pickle.dump(res,open('size.pkl','wb'))
