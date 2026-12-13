import sys, re, collections, pickle
sys.path.insert(0,'.')
from base import *
rows=load(('candidate','default','codemode','direct'))
pickle.dump(rows,open('rows.pkl','wb'))
TOK=re.compile(r'[A-Za-z_][\w.-]{3,}|\d[\d,.]*\d|\d')
def newinfo(d):
    if 'l_res' not in d: return set()
    fin=set(TOK.findall(d['f_textstr'])); res=set(TOK.findall(d['l_res']))
    prior=d['prior']
    return {t for t in fin&res if t not in prior and not t.isdigit() or (t.isdigit() and len(t)>=2 and t not in prior and t in res and t in fin)}
for d in rows:
    d['new']=newinfo(d)
pickle.dump(rows,open('rows.pkl','wb'))
def tab(arm):
    print('\n### arm',arm)
    g=collections.defaultdict(list)
    for d in rows:
        if d['arm']!=arm: continue
        if d['exp'].endswith('direct') and arm=='candidate': key=(d['model'],'ab-E2')
        else: key=(d['model'],d['source'][:3])
        g[key].append(d)
    for k in sorted(g):
        R=g[k]; n=len(R); C=sum(d['cost'] for d in R)
        ok=[d for d in R if d['fin_ok']]
        F=sum(d['f_cost'] for d in ok)
        p=PR[k[0]]
        # output split by chars
        th=sum(d['f_cout']*d['f_think']/max(1,d['f_think']+d['f_text']) for d in ok)
        tx=sum(d['f_cout']-d['f_cout']*d['f_think']/max(1,d['f_think']+d['f_text']) for d in ok)
        cw=sum(d['f_cwrite'] for d in ok); cr=sum(d['f_cread'] for d in ok); ci=F-sum(d['f_cout']+d['f_cwrite']+d['f_cread'] for d in ok)
        cats=collections.Counter(d.get('l_prim') for d in ok)
        err=sum(1 for d in ok if d.get('l_err'))
        new=sum(1 for d in ok if d['new'])
        ttxt=sum(d.get('tool_turns_text',0) for d in R)/max(1,sum(d.get('tool_turns',0) for d in R))
        ltxt=sum(1 for d in ok if d.get('l_text',0)>0)
        andr=sum(d.get('n_and',0) for d in R)/max(1,sum(d.get('n_calls',0) for d in R))
        print(f"{k} n={n} finok={len(ok)} $/run={C/n:.4f} final%={100*F/C:.1f} [out-think {100*th/C:.1f} out-text {100*tx/C:.1f} write {100*cw/C:.1f} read {100*cr/C:.1f} in {100*ci/C:.2f}]")
        print(f"   finaltext chars med={sorted(d['f_text'] for d in ok)[len(ok)//2]} mean={sum(d['f_text'] for d in ok)/len(ok):.0f} think chars mean={sum(d['f_think'] for d in ok)/len(ok):.0f} out tok mean={sum(d['f_out'] for d in ok)/len(ok):.0f}")
        print(f"   lastcat={dict(cats)} lastErr={err} newinfo={new}/{len(ok)} textBeforeCall(all tool turns)={ttxt:.2f} lastToolTurnHasText={ltxt}/{len(ok)} calls with &&={andr:.2f}")
for a in ('candidate','default','codemode'): tab(a)
