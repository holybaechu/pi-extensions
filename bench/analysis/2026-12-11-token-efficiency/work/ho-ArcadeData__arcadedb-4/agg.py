import json, statistics as st
S=json.load(open('D:/Projects/epsilon/.audit/edge3/work/ho-ArcadeData__arcadedb-4/summary.json'))
import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
K=['explore','edit','test','verify','deadend','final','prefix']
T=['out_args','out_think','out_text','cache_write','cache_read']
for model in ('opus','sonnet'):
  arms={}
  for arm in ('candidate','codemode','default'):
    rs=[(int(k),v) for k,v in S.items() if v['model']==model and v['arm']==arm]
    for sub,flt in (('all3',lambda v:True),('solved',lambda v:v['status']=='solved')):
      sel=[v for k,v in rs if flt(v)]
      n=len(sel)
      m={x:sum(v['lab'].get(x,0) for v in sel)/n for x in K}
      p={x:sum(v['pterm'].get(x,0) for v in sel)/n for x in T}
      arms[(arm,sub)]=(m,p,n,sum(v['cost'] for v in sel)/n)
    # table
    ids=[k for k,v in rs]
    q=db.execute(f"select cost,turns,t_output,t_write,result_chars,status from runs where id in ({','.join(map(str,ids))})").fetchall()
    med=lambda i: st.median(r[i] for r in q)
    print(f"{model} {arm}: med cost {med(0):.4f} turns {med(1)} out {med(2)} cw {med(3)} res {med(4)} solved {sum(r[5]=='solved' for r in q)}/3 | mean cost {st.mean(r[0] for r in q):.4f}")
  for sub in ('all3','solved'):
    print(' --',model,sub,'gap candidate minus X (mean $/run)')
    mc,pc,nc,cc=arms[('candidate',sub)]
    for other in ('codemode','default'):
      mo,po,no,co=arms[(other,sub)]
      print(f'   vs {other}: total {cc-co:+.4f} ({(cc-co)/co*100:+.1f}%) n={nc}/{no}')
      print('     terms:',{x:round(pc[x]-po[x],4) for x in T})
      print('     kinds:',{x:round(mc[x]-mo[x],4) for x in K})
