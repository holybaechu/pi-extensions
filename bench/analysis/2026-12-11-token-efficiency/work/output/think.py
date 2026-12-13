# Thinking tokens per turn (residual: output - 0.41*call_chars - 65*calls - 0.38*text) by the kind of result that preceded the turn.
import sqlite3,collections,re
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
agg=collections.defaultdict(lambda:[0,0.0,0])
tot=collections.Counter()
for rid,model,arm,src in db.execute("select id,model,arm,source from runs where exp not like '%direct' and source!='automationbench'"):
    turns=db.execute("select idx,output,call_chars,n_calls,text_chars,thinking_chars from turns where run=? order by idx",(rid,)).fetchall()
    calls=collections.defaultdict(list)
    for t,iserr,ex,tr,rc,res in db.execute("select turn,is_error,exit_code,truncated,result_chars,result from calls where run=?",(rid,)):
        calls[t].append((iserr,ex,tr,rc,res))
    for idx,o,cc,nc,tx,thc in turns:
        th=max(0,o-0.41*cc-65*nc-0.38*tx) if thc>0 else 0
        if idx==0: kind='first'
        else:
            pr=calls.get(idx-1,[])
            if not pr: kind='none'
            elif any(c[0] or (c[1] not in (None,0)) or re.search(r'Traceback|error:|Error:|FAILED|BUILD FAILURE|No such file',c[4] or '') for c in pr): kind='error/fail'
            elif any(c[2] for c in pr): kind='cut'
            elif sum(c[3] for c in pr)>10000: kind='large>10k'
            elif sum(c[3] for c in pr)<200: kind='tiny<200'
            else: kind='normal'
        a=agg[(model,arm,kind)];a[0]+=1;a[1]+=th;a[2]+=(thc>0)
        tot[(model,arm)]+=th
for model in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    print(model,arm,'total think tok',int(tot[(model,arm)]),' '.join('%s n=%d th/turn=%.0f think%%=%.0f share=%.0f%%'%(k,a[0],a[1]/a[0],100*a[2]/a[0],100*a[1]/tot[(model,arm)]) for (m,ar,k),a in sorted(agg.items()) if m==model and ar==arm))
