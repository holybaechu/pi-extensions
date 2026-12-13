import sqlite3,collections,json,re
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
E1=('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi')
PR={'opus':(20,5,0.2,4),'sonnet':(10,2.5,0.1,2)}
c=sqlite3.connect(DB,uri=True)
runs={}
for r in c.execute("select id,model,arm,task,source,rep,status,cost,c_warm from runs where exp in (?,?) and source in ('swe-rebench','shellbench')",E1):
    runs[r[0]]=dict(zip('id model arm task source rep status cost warm'.split(),r))
T=collections.defaultdict(list)
for r in c.execute("select run,idx,input,output,cache_read,cache_write,cost,text,thinking from turns order by run,idx"):
    if r[0] in runs: T[r[0]].append(dict(zip('run idx inp out cr cw cost text think'.split(),r)))
C=collections.defaultdict(list)
for r in c.execute("select run,turn,idx,tool,cmd,args_json,result,exit_code from calls order by run,turn,idx"):
    if r[0] in runs: C[(r[0],r[1])].append(dict(zip('run turn idx tool cmd args res exit'.split(),r)))
def tcost(rid,j,t):
    po,pw,pr,pi=PR[runs[rid]['model']]
    return (t['out']*po+t['cw']*pw+t['cr']*pr+t['inp']*pi)/1e6
def replay(rid,rem):
    ts=T[rid]; n=len(ts); po,pw,pr,pi=PR[runs[rid]['model']]
    S=[ts[i+1]['cw'] if i+1<n else ts[i]['out'] for i in range(n)]
    P0=ts[0]['cw']+ts[0]['cr']
    cost=0; prev=None; ctx_before_prev=0
    for j in range(n):
        if j in rem: continue
        t=ts[j]
        if prev is None:
            cost+=(t['out']*po+t['cw']*pw+t['cr']*pr+t['inp']*pi)/1e6; base=P0 if j==0 else None
            if j!=0: raise Exception('turn0 removed')
            readable=P0
        else:
            cost+=(t['out']*po+t['inp']*pi+S[prev]*pw+readable*pr)/1e6
            readable+=S[prev]
        prev=j
    return cost
