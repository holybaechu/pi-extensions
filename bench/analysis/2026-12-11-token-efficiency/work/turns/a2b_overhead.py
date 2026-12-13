import pickle, statistics as st
from collections import defaultdict
runs, T = pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
def fit(xs,ys):
    mx,my=st.mean(xs),st.mean(ys); b=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs); return my-b*mx,b
for model in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    xs=[];ys=[]; allth=[]
    for r in runs.values():
        if r['model']!=model or r['arm']!=arm or r['source']=='automationbench' or 'direct' in r['exp']: continue
        for t in T[r['id']]:
            if len(t['calls'])==1 and t['think_ch']==0 and t['text_ch']==0:
                xs.append(t['call_ch']); ys.append(t['output'])
            if t['calls']: allth.append(t['think_ch']>0)
    a,b=fit(xs,ys)
    small=[y-x/2.6 for x,y in zip(xs,ys) if x<400]
    print(model,arm,'n=%d  out = %.1f + %.3f*call_ch ; median(out - ch/2.6) for call<400ch = %.0f ; share of call turns with visible thinking %.2f'%(len(xs),a,b,st.median(small),sum(allth)/len(allth)))
