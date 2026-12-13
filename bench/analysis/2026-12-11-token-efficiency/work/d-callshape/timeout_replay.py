# Saving from dropping the `timeout` field from Shellmode's bash schema, replayed per candidate run (E1, coding).
# Per bash call: F_out output tokens saved; F_in tokens of the tool_use no longer carried in history
# (written to cache once at the next request, read on each later turn). Replacement: a `timeout N ` prefix of P tokens
# on a share q of calls (codemode arm's rate of passing an optional timeout: Opus SWE 75/260, Sonnet SWE 19/146, SB 0/332).
import sqlite3,json,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PRICE={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
Q={('opus','swe-rebench'):75/260,('sonnet','swe-rebench'):19/146,('opus','shellbench'):0.0,('sonnet','shellbench'):0.0,
   ('opus','automationbench'):0.0,('sonnet','automationbench'):1/12}
SCEN={'low':dict(F={'opus':11,'sonnet':10},Fin=5,P=5,qmul=1.5,qadd=0.05),
      'expected':dict(F={'opus':19,'sonnet':18},Fin=10,P=4,qmul=1.0,qadd=0.0),
      'high':dict(F={'opus':21.5,'sonnet':22},Fin=18,P=4,qmul=0.7,qadd=0.0)}
runs=db.execute("select id,model,source,cost,turns from runs where arm='candidate' and exp not like '%direct'").fetchall()
for name,s in SCEN.items():
    tot=collections.Counter(); cost=collections.Counter(); n=collections.Counter()
    for rid,model,src,c,nt in runs:
        key=(model,src); cost[key]+=c; n[key]+=1
        po,pw,pr=PRICE[model]; q=min(1,Q[key]*s['qmul']+s['qadd'])
        for turn, in db.execute("select turn from calls where run=? and tool='bash'",(rid,)):
            later=max(nt-1-turn,0)
            save=s['F'][model]*po+s['Fin']*(pw+pr*later)
            back=q*s['P']*(po+pw+pr*later)
            tot[key]+=(save-back)/1e6
    print(name,' '.join('%s/%s %.2f%% ($%.4f/run)'%(k[0],k[1][:3],100*tot[k]/cost[k],tot[k]/n[k]) for k in sorted(tot)))
