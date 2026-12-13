# Net saving per variant, cell and accounting, low/expected/high. Inputs from size.py (measured) + adoption assumptions (guesses, justified in the report).
import pickle
S=pickle.load(open('size.pkl','rb'))
ADOPT={ # alpha low/exp/high, beta (failed done attempts per adopting run) low/exp/high-case
 ('opus','swe'):((0.25,0.45,0.70),(0.30,0.20,0.10)),
 ('opus','she'):((0.30,0.60,0.85),(0.10,0.05,0.03)),
 ('sonnet','swe'):((0.15,0.40,0.70),(0.40,0.25,0.10)),
 ('sonnet','she'):((0.10,0.35,0.60),(0.10,0.05,0.03)),
 ('opus','aut'):((0.20,0.45,0.70),(0.15,0.10,0.05)),
 ('sonnet','aut'):((0.15,0.35,0.60),(0.15,0.10,0.05)),
}
KS={'A_done_full_summary':(1.0,0.9,0.7),'A2_done_short_summary':(0.6,0.4,0.25),'E_done_no_summary':(0.15,0.05,0.0)}
def net(c,k,a,b,acct):
    x=S[c]
    base={'bench':x['Pr']+x['Ww']+x['think']+(1-k)*x['text'],
          's5':x['Pr']+x['Wr']+x['think']+(1-k)*(x['text']+x['Tw']),
          'late':x['Pr']+x['Ww']+x['think']+(1-k)*(x['text']+x['Tw'])}[acct]
    waste=b*k*(x['text']+x['Tw'])
    return a*(base-waste)-x['desc']
for v,ks in KS.items():
    print('\n##',v)
    for c,(al,be) in ADOPT.items():
        out=[]
        for acct in ('bench','s5','late'):
            vals=[net(c,ks[i],al[i],be[i],acct) for i in range(3)]
            out.append(f"{acct}: "+' / '.join(f'{z:.1f}' for z in vals))
        print(c,' | '.join(out))
print('\n## D_short_final_line (no termination): shrink of final text 0.15/0.35/0.55')
for c in ADOPT:
    x=S[c]; out=[]
    for acct in ('bench','s5','late'):
        add = x['text'] if acct=='bench' else x['text']+x['Tw']
        out.append(f"{acct}: "+' / '.join(f'{s*add-x["desc"]:.1f}' for s in (0.15,0.35,0.55)))
    print(c,' | '.join(out))
