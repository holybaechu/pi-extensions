# cost structure per arm: output/write/read/warm shares; prefix $ (as run, and cold-start counterfactual); const tokens
import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':dict(o=20,w=5,r=.2),'sonnet':dict(o=10,w=2.5,r=.1)}
CONST={'candidate':1312,'default':2347,'codemode':2932}
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    for arm in ('candidate','default','codemode'):
        pr=P[model]
        rows=db.execute("select id,cost,c_output,c_write,c_read,c_warm,c_input,turns from runs where model=? and source=? and arm=? and exp like '%stock-pi'",(model,src,arm)).fetchall()
        n=len(rows); C=sum(r[1] for r in rows)
        sh=[sum(r[i] for r in rows)/C*100 for i in (2,3,4,5,6)]
        p0=0; p0cold=0; constd=0; constcold=0; t0w=0
        for rid,cost,*_ ,turns in rows:
            t=db.execute("select input+cache_read+cache_write,cache_read,cache_write,c_read+c_write from turns where run=? and idx=0",(rid,)).fetchone()
            nt=db.execute("select count(*) from turns where run=?",(rid,)).fetchone()[0]
            p0+=t[3]+t[0]*pr['r']*(nt-1)/1e6
            p0cold+=t[0]*pr['w']/1e6+t[0]*pr['r']*(nt-1)/1e6
            k=CONST[arm]; constd+=k*pr['r']*nt/1e6; constcold+=k*(pr['w']+pr['r']*(nt-1))/1e6
            t0w+=t[2]
        print(model,src,arm,n,'$%.4f'%(C/n),'out %.0f%% write %.0f%% read %.1f%% warm %.2f%% input %.2f%%'%tuple(sh),
              '| prefix(all of turn0 prompt) %.1f%% (cold %.1f%%) | const sys+tools %d tok: %.1f%% warm-bench, %.1f%% cold'%(100*p0/C,100*p0cold/C,CONST[arm],100*constd/C,100*constcold/C))
