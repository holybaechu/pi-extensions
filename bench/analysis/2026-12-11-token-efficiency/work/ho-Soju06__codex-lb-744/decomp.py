import sqlite3, statistics as st, json
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
# hand labels per turn (checked by eye against tl.py show): E explore, Ed edit, T test during fix, V verify after last code edit, O openspec docs, D dead end/rework, F final
L={
61:"E E E E E Ed Ed V O V F",
135:"E E E E E E Ed Ed Ed Ed T Ed O O O F",
206:"E E E E E E E Ed Ed Ed Ed Ed T Ed V D O O O F",
62:"E E E E E Ed O F",
133:"E E E E D D Ed Ed O F",
207:"E E E E Ed Ed V F",
63:"E E E E E Ed Ed V O F",
134:"E E E E E Ed Ed V O F",
205:"E E E E E E Ed Ed O F",
277:"E Ed D Ed F",351:"E Ed D Ed F",422:"E Ed D Ed F",
278:"E Ed F",349:"E Ed F",423:"E Ed F",
279:"E Ed D D F",350:"E Ed D Ed F",421:"E Ed D F",
}
P={'opus':(20,5,0.2,4),'sonnet':(10,2.5,0.1,2)}
out={}
for rid,model,arm,rep,cost,status,cw in db.execute("select id,model,arm,rep,cost,status,c_warm from runs where task like 'Soju06__codex-lb-7%'"):
    lab=L[rid].split()
    T=db.execute("select idx,output,cache_write,cache_read,input,c_output,c_write,c_read,cost,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(rid,)).fetchall()
    assert len(T)==len(lab),(rid,len(T),len(lab))
    r=dict(model=model,arm=arm,rep=rep,cost=cost,status=status,turns=len(T),warm=cw)
    r['out_tok']=sum(t[1] for t in T); r['cw_tok']=sum(t[2] for t in T); r['cr_tok']=sum(t[3] for t in T)
    r['res_chars']=db.execute("select sum(result_chars) from calls where run=?",(rid,)).fetchone()[0]
    r['n_calls']=db.execute("select count(*) from calls where run=?",(rid,)).fetchone()[0]
    terms=dict(args=0,think=0,text=0,cw=0,cr=0,inp=0)
    kinds={}
    for i,t in enumerate(T):
        idx,o,w,rd,inp,co,cwr,crd,c,th,tx,ca=t
        tot=(th or 0)+(tx or 0)+(ca or 0)
        if tot==0: tot=1;ca=1
        terms['think']+=co*(th or 0)/tot; terms['text']+=co*(tx or 0)/tot; terms['args']+=co*(ca or 0)/tot
        terms['cw']+=cwr; terms['cr']+=crd; terms['inp']+=c-co-cwr-crd
        # step cost: own output -> its label; this turn's write+read+input -> previous turn's label (or prefix)
        k=lab[i]
        kinds[k]=kinds.get(k,0)+co
        pk=lab[i-1] if i>0 else 'prefix'
        kinds[pk]=kinds.get(pk,0)+cwr+crd+(c-co-cwr-crd)
    pass
    r['terms']=terms; r['kinds']=kinds; r['labels']=lab
    out[rid]=r
json.dump(out,open('D:/Projects/epsilon/.audit/edge3/work/ho-Soju06__codex-lb-744/decomp.json','w'),indent=1)
# check sums
for rid,r in out.items():
    s=sum(r['kinds'].values()); s2=sum(r['terms'].values())
    if abs(s-r['cost'])>1e-3 or abs(s2-r['cost'])>1e-3: print('MISMATCH',rid,r['cost'],s,s2)
# table
print("model arm | med cost | med turns | med out | med cw | med res | solved")
for m in ('opus','sonnet'):
    for a in ('candidate','default','codemode'):
        R=[r for r in out.values() if r['model']==m and r['arm']==a]
        f=lambda k: st.median(r[k] for r in R)
        print(m,a,'|',round(f('cost'),4),'|',f('turns'),'|',f('out_tok'),'|',f('cw_tok'),'|',f('res_chars'),'|',sum(r['status']=='solved' for r in R),'| mean',round(st.mean(r['cost'] for r in R),4), 'reps',[round(r['cost'],3) for r in sorted(R,key=lambda r:r['rep'])])
print()
KS=['prefix','E','Ed','T','V','O','D','F']
TS=['args','think','text','cw','cr','inp']
for m in ('opus','sonnet'):
    means={}
    for a in ('candidate','default','codemode'):
        R=[r for r in out.values() if r['model']==m and r['arm']==a]
        means[a]=({k:st.mean(r['kinds'].get(k,0) for r in R) for k in KS},{k:st.mean(r['terms'][k] for r in R) for k in TS},st.mean(r['cost'] for r in R))
        print(m,a,'mean',round(means[a][2],4),'kinds',{k:round(v,4) for k,v in means[a][0].items()},'terms',{k:round(v,4) for k,v in means[a][1].items()})
    for b in ('default','codemode'):
        print(' GAP cand-'+b, round(means['candidate'][2]-means[b][2],4), 'kinds',{k:round(means['candidate'][0][k]-means[b][0][k],4) for k in KS}, 'terms',{k:round(means['candidate'][1][k]-means[b][1][k],4) for k in TS})
print()
for rid,r in sorted(out.items(),key=lambda x:(x[1]['model'],x[1]['arm'],x[1]['rep'])):
    print(rid,r['model'],r['arm'],r['rep'],round(r['cost'],4),{k:round(v,4) for k,v in r['kinds'].items() if v},{k:round(v,4) for k,v in r['terms'].items()})
