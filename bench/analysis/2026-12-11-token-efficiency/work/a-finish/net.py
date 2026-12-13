# Own net-saving model. Pools are measured (pools2.py, cost-weighted, % of candidate cell cost, E1).
# Adoption numbers are guesses; see report.
P={ # read, write(W of prev turn), think, text, textCW, W at read price, desc line cost, out-token price share per token
 ('opus','swe'):dict(rd=1.40,wr=1.58,th=.33,tx=4.32,tw=1.08,wrr=.06,desc=.12,tok=20e-6/0.3483*100),
 ('opus','she'):dict(rd=1.79,wr=4.58,th=.40,tx=6.39,tw=1.60,wrr=.18,desc=.13,tok=20e-6/0.2754*100),
 ('sonnet','swe'):dict(rd=1.66,wr=4.42,th=.07,tx=5.98,tw=1.50,wrr=.18,desc=.22,tok=10e-6/0.0804*100),
 ('sonnet','she'):dict(rd=1.84,wr=5.70,th=.02,tx=8.03,tw=2.01,wrr=.23,desc=.19,tok=10e-6/0.0883*100),
 ('opus','aut'):dict(rd=1.77,wr=5.03,th=.64,tx=7.48,tw=1.87,wrr=.20,desc=.26,tok=20e-6/0.1455*100),
 ('sonnet','aut'):dict(rd=1.93,wr=8.35,th=.08,tx=9.02,tw=2.26,wrr=.33,desc=.39,tok=10e-6/0.0429*100),
}
# alpha = share of runs that end on a chained, exit-0 done call
A0={('opus','swe'):(.15,.30,.50),('opus','she'):(.30,.50,.75),('sonnet','swe'):(.15,.35,.60),('sonnet','she'):(.20,.40,.65),('opus','aut'):(.15,.35,.60),('sonnet','aut'):(.15,.35,.60)}
A1={('opus','swe'):(.10,.25,.45),('opus','she'):(.20,.40,.65),('sonnet','swe'):(.05,.20,.45),('sonnet','she'):(.05,.25,.50),('opus','aut'):(.10,.30,.55),('sonnet','aut'):(.05,.25,.50)}
B={('opus','swe'):(.3,.2,.1),('opus','she'):(.1,.05,.03),('sonnet','swe'):(.4,.25,.1),('sonnet','she'):(.1,.05,.03),('opus','aut'):(.15,.1,.05),('sonnet','aut'):(.15,.1,.05)}
def gross(x,acct,k):
    if acct=='bench': return x['rd']+x['wr']+x['th']+(1-k)*x['tx']
    if acct=='s5':    return x['rd']+x['wrr']+x['th']+(1-k)*(x['tx']+x['tw'])
    return x['rd']+x['wr']+x['th']+(1-k)*(x['tx']+x['tw'])
def tx(x,acct): return x['tx'] if acct=='bench' else x['tx']+x['tw']
res={}
for c,x in P.items():
    for acct in ('bench','s5','late'):
        r={}
        # F0: chained alpha saves the whole final turn minus 6 tokens; of the rest, a share sa issue a standalone
        # `shellmode done` after looking (saves the text minus ~65 output tokens); k = text kept as lead-in.
        v=[]
        for i,(k,sa) in enumerate([(.15,.1),(.05,.25),(0,.4)]):
            a=A0[c][i]; b=B[c][i]
            chain=a*(gross(x,acct,k)-6*x['tok'])
            stand=(1-a)*sa*((1-k)*tx(x,acct)-65*x['tok'])
            v.append(chain+stand-x['desc'])
        r['F0']=v
        # F1: summary <=3 sentences before the last call; k relative to today's text. Non-adopters shorten text by s.
        v=[]
        for i,(k,s) in enumerate([(.6,0),(.4,.15),(.25,.3)]):
            a=A1[c][i]; b=B[c][i]
            v.append(a*(gross(x,acct,k)-b*k*tx(x,acct)-6*x['tok'])+(1-a)*s*tx(x,acct)-x['desc'])
        r['F1']=v
        v=[]
        for i,k in enumerate([1.0,.9,.75]):
            a=A1[c][i]; b=B[c][i]
            v.append(a*(gross(x,acct,k)-b*k*tx(x,acct)-6*x['tok'])-x['desc'])
        r['F2']=v
        r['F3']=[s*tx(x,acct)-x['desc']*0.45 for s in (.1,.3,.5)]   # ~25-token line vs ~55
        res[(c,acct)]=r
for v in ('F0','F1','F2','F3'):
    print('##',v)
    for c in P:
        print(' ',c,' | '.join(acct+': '+' / '.join(f'{z:.1f}' for z in res[(c,acct)][v]) for acct in ('bench','s5','late')))
