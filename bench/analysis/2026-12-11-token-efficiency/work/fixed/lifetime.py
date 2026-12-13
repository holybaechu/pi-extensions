# token-weighted mean later reads R for result tokens and output tokens; $ per 1k result chars; share of cache-read $ by origin
import sqlite3, collections
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':dict(o=20,w=5,r=.2),'sonnet':dict(o=10,w=2.5,r=.1)}
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench','automationbench'):
    for arm in ('candidate','default','codemode'):
        pr=P[model]; A=collections.Counter()
        rows=db.execute("select id,cost,c_read,c_write,c_output from runs where model=? and source=? and arm=? and exp like '%stock-pi'",(model,src,arm)).fetchall()
        for rid,cost,cr,cw,co in rows:
            T=db.execute("select idx,input+cache_read+cache_write,output from turns where run=? order by idx",(rid,)).fetchall(); n=len(T)
            rc=dict(db.execute("select turn,sum(result_chars) from calls where run=? group by turn",(rid,)).fetchall())
            A['cost']+=cost; A['cread']+=cr; A['p0read']+=T[0][1]*(n-1)*pr['r']/1e6
            for i in range(n-1):
                d=T[i+1][1]-T[i][1]-T[i][2]; R=n-1-(i+1)
                A['res_tok']+=max(d,0); A['res_tokR']+=max(d,0)*R; A['res_chars']+=rc.get(T[i][0],0) or 0
                A['out_tok']+=T[i][2]; A['out_tokR']+=T[i][2]*R
                A['res_read$']+=max(d,0)*R*pr['r']/1e6; A['out_read$']+=T[i][2]*R*pr['r']/1e6
                A['out_write$']+=T[i][2]*pr['w']/1e6
        Rr=A['res_tokR']/A['res_tok']; Ro=A['out_tokR']/A['out_tok']
        cpt=A['res_tok']/A['res_chars'] if A['res_chars'] else 0
        per1k=1000*cpt*(pr['w']+pr['r']*Rr)/1e6
        n=len(rows)
        print(model,src,arm,'R(results)=%.1f R(output)=%.1f | $ per 1k result chars %.4f | cache-read $ split: prefix %.0f%% results+ovh %.0f%% own output %.0f%% | own output write-back $/run %.4f (%.1f%% cost) + its reads %.1f%%'%(
            Rr,Ro,per1k,100*A['p0read']/A['cread'],100*A['res_read$']/A['cread'],100*A['out_read$']/A['cread'],A['out_write$']/n,100*A['out_write$']/A['cost'],100*A['out_read$']/A['cost']))
