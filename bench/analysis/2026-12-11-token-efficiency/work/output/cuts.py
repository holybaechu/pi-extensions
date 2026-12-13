# After a capped (cut) result in the candidate arm: what is the next call, and what output does the follow-up turn cost?
import sqlite3,re,collections,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
PATH=re.compile(r"[\w./~-]*\.\w{1,5}\b|[\w.-]+/[\w./-]+")
agg=collections.defaultdict(collections.Counter)
samples=[]
for rid,model,src,cost in db.execute("select id,model,source,cost from runs where arm='candidate' and exp not like '%direct' and source!='automationbench'"):
    calls=db.execute("select turn,idx,cmd,result,truncated from calls where run=? order by turn,idx",(rid,)).fetchall()
    turns={i:(o,th) for i,o,th in db.execute("select idx,output,thinking_chars from turns where run=?",(rid,))}
    k=(model,src)
    for j,(t,i,cmd,res,tr) in enumerate(calls):
        if not tr: continue
        agg[k]['cuts']+=1
        m=re.search(r"Full output: (\S+?)\]",res); log=m.group(1) if m else None
        nxt=[c for c in calls if c[0]==t+1]
        if not nxt: agg[k]['last']+=1; continue
        ncmd=' '.join(c[2] for c in nxt)
        if log and log in ncmd: kind='openlog'
        else:
            p1=set(PATH.findall(cmd))-{'/dev/null'}; p2=set(PATH.findall(ncmd))
            kind='reread' if p1 & p2 else 'other'
        agg[k][kind]+=1
        o,th=turns[t+1]
        agg[k][kind+'_out']+=o
        if len(samples)<12 and kind=='reread': samples.append((model,cmd[:150].replace('\n',' '),'==>',ncmd[:150].replace('\n',' ')))
for k,a in sorted(agg.items()):
    print(k,dict(a))
for s in samples: print(s)
