# per-step attribution: output at turn k; cache write at turn k+1 (minus nothing) -> step k; turn0 write -> prefix;
# cache reads at turn j spread over prior blocks by token size. Output split args/text/thinking by est tokens.
import sqlite3, statistics as st
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
E,X,D,V,T,F,P,TS='explore','edit','dead','verify','test','final','prefix','testfix'
L={
57:[E,E,E,E,D,X,E,T,V,F],128:[E,E,E,D,X,E,T,F],199:[E,E,E,E,D,X,E,X,T,TS,TS,F],
55:[E,E,E,E,X,T,V,F],129:[E,E,E,E,X,E,T,V,F],200:[E,E,E,E,E,X,X,T,V,F],
56:[E,E,E,X,E,T,V,F],127:[E,E,E,X,E,E,T,V,F],201:[E,E,E,E,X,E,T,F],
273:[E,E,E,D,X,F],344:[E,E,D,X,F],415:[E,E,E,D,X,F],
271:[E,E,D,X,F],345:[E,E,E,X,F],416:[E,E,E,X,F],
272:[E,E,E,D,X,F],343:[E,E,E,D,X,F],417:[E,E,D,X,F]}
PR={'opus':(20,5,.2),'sonnet':(10,2.5,.1)}
res={}
for rid,labs in L.items():
    model,arm=db.execute("select model,arm from runs where id=?",(rid,)).fetchone()
    po,pw,pr=PR[model]
    tr=db.execute("select idx,output,cache_write,cache_read,c_output,c_write,c_read,thinking_chars,text_chars,call_chars,cost from turns where run=? order by idx",(rid,)).fetchall()
    assert len(tr)==len(labs),(rid,len(tr),len(labs))
    acc={}
    def add(k,v): acc[k]=acc.get(k,0)+v
    blocks=[]  # (label, tokens)
    for i,(idx,out,cw,crd,co,cwc,crc,th,tx,cl,cost) in enumerate(tr):
        lab=labs[i]
        # cache write of this turn belongs to previous step (or prefix)
        wl=P if i==0 else labs[i-1]
        add(('w',wl),cwc)
        # reads spread over existing blocks
        tot=sum(t for _,t in blocks) or 1
        if i==0: add(('r',P),crc)
        else:
            for bl,t in blocks: add(('r',bl),crc*t/tot)
        blocks.append((wl,cw))
        # output split
        a=cl/3.0; x=tx/4.0; t=max(0,out-a-x)
        s=a+x+t or 1
        add(('oa',lab),co*a/s); add(('ox',lab),co*x/s); add(('ot',lab),co*t/s)
        add(('in',lab),cost-co-cwc-crc)
    res[rid]=(model,arm,acc)
import json
json.dump({k:[v[0],v[1],{f'{a}|{b}':c for (a,b),c in v[2].items()}] for k,v in res.items()},open('D:/Projects/epsilon/.audit/edge3/work/ho-kestra-io__kestra-1611/decomp.json','w'),indent=0)
# aggregate means per arm/model
for model in ('opus','sonnet'):
  arms={}
  for rid,(m,a,acc) in res.items():
    if m!=model: continue
    arms.setdefault(a,[]).append(acc)
  def mean(a,f): return sum(f(x) for x in arms[a])/len(arms[a])
  print('==',model)
  terms=['oa','ox','ot','w','r']
  for a in ('candidate','codemode','default'):
    print(a,'total %.4f'%mean(a,lambda x:sum(x.values())), ' '.join('%s %.4f'%(t,mean(a,lambda x:sum(v for (k,_),v in x.items() if k==t))) for t in terms))
  labs=[P,E,X,T,V,TS,D,F]
  for a in ('candidate','codemode','default'):
    print(a,' '.join('%s %.4f'%(l,mean(a,lambda x:sum(v for (_,k),v in x.items() if k==l))) for l in labs))
  for b in ('codemode','default'):
    print('gap cand-%s'%b,' '.join('%s %+.4f'%(t,mean('candidate',lambda x:sum(v for (k,_),v in x.items() if k==t))-mean(b,lambda x:sum(v for (k,_),v in x.items() if k==t))) for t in terms))
    print('gap cand-%s'%b,' '.join('%s %+.4f'%(l,mean('candidate',lambda x:sum(v for (_,k),v in x.items() if k==l))-mean(b,lambda x:sum(v for (_,k),v in x.items() if k==l))) for l in labs))
# per run dead-end and testfix
for rid,(m,a,acc) in res.items():
    d=sum(v for (_,k),v in acc.items() if k==D); ts=sum(v for (_,k),v in acc.items() if k==TS)
    if d or ts: print(rid,m,a,'dead %.4f testfix %.4f'%(d,ts))
