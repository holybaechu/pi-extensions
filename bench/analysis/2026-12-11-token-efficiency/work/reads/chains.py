import sys,collections,json,statistics as stt
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *; from cls import *; from views import *
c=db()
EV=[]
for run,model,arm,source,task,rep,status,cost,turns in runs(c):
    TT={i:(cr,co,o) for i,cr,co,o in c.execute("select idx,c_read,c_output,output from turns where run=?",(run,))}
    N=len(TT)
    calls=[]
    for t,i,tool,cmd,aj,res,ac in c.execute("select turn,idx,tool,cmd,args_json,result,arg_chars from calls where run=? order by turn,idx",(run,)):
        lab,ks=classify_call(tool,cmd or '',aj or '{}')
        v,g=call_views(tool,cmd or '',aj or '{}')
        hits=grep_hits(res,g) if g else []
        calls.append(dict(t=t,i=i,tool=tool,cmd=cmd or '',res=res or '',lab=lab,ks=ks,v=v,g=g,hits=hits,ac=ac))
    nturn_calls=collections.Counter(x['t'] for x in calls)
    used_B=set()
    for a in calls:
        for b in calls:
            if not (a['t']<b['t']<=a['t']+2) or not b['v']: continue
            if id(b) in used_B: continue
            typ=None; pred=None; win=None
            hf=collections.defaultdict(list)
            for f,ln,ism in a['hits']:
                if ism: hf[bname(f) if f else None].append(ln)
            for f,s,e in b['v']:
                bn=bname(f)
                if a['g'] and (bn in hf or (None in hf and len(a['g'])==1)):
                    H=hf.get(bn) or hf.get(None) or []
                    typ='search->read'
                    if e is None: pred='whole-file'; continue
                    inr=[h for h in H if s<=h<=e]
                    if inr: pred='hit-in-range'; win=(min(inr)-s,e-max(inr),e-s+1)
                    elif H: pred='hit-not-in-range'
                    break
                if 'list' in a['ks'] and bn and bn in a['res'] and typ is None:
                    typ='list->read'; pred='listed'
                for fa,sa,ea in a['v']:
                    if bname(fa)==bn and ea and s and s>sa and ea-10<=s<=ea+100 and typ is None:
                        typ='head->rest' if sa<=1 else 'range->next'; pred=(s-ea)
            if typ:
                used_B.add(id(b))
                cr,co,o=TT.get(b['t'],(0,0,0))
                w,r=tokcost(model,len(b['res']),b['t'],N)
                EV.append(dict(run=run,model=model,arm=arm,source=source,typ=typ,pred=pred if not isinstance(pred,int) else 'adjacent',win=win,
                   Bchars=len(b['res']),Bcost=w+r,Bturn_read=cr,Bturn_out=co,Bargs=b['ac'],Bsole=nturn_calls[b['t']]==1,Acmd=a['cmd'][:150],Bcmd=b['cmd'][:150],samet=a['t']+1==b['t']))
json.dump(EV,open('D:/Projects/epsilon/.audit/edge3/work/reads/chains.json','w'))
tot=collections.defaultdict(float);nr=collections.Counter()
for run,model,arm,source,*_,cost,turns in runs(c): tot[(model,arm,source)]+=cost;nr[(model,arm,source)]+=1
agg=collections.defaultdict(list)
for e in EV: agg[(e['model'],e['source'],e['arm'],e['typ'])].append(e)
print('model source arm type | n per-run | B result $/run  B-turn cacheread $/run  B-turn output $/run | %arm(turn read+out) | pred counts')
for k,L in sorted(agg.items()):
    g=(k[0],k[2],k[1]); n=nr[g]; T=tot[g]
    br=sum(e['Bturn_read'] for e in L)/n; bo=sum(e['Bturn_out'] for e in L)/n; bc=sum(e['Bcost'] for e in L)/n
    print(*k,'|',len(L),f"{len(L)/n:.2f}",'|',f"{bc:.4f} {br:.4f} {bo:.4f}",'|',f"{100*(br+bo)/T:.1f}%",dict(collections.Counter(e['pred'] for e in L)))
# window stats for predictable search->read
for m in ('opus','sonnet'):
    W=[e['win'] for e in EV if e['model']==m and e['win'] and e['source']=='swe-rebench']
    if W:
        print(m,'hit-in-range n',len(W),'lines before hit median',stt.median(w[0] for w in W),'after',stt.median(w[1] for w in W),'range len median',stt.median(w[2] for w in W),
          'share ranges within +-10 of hits',sum(1 for w in W if w[0]<=10 and w[1]<=10)/len(W),'+-30',sum(1 for w in W if w[0]<=30 and w[1]<=30)/len(W))
