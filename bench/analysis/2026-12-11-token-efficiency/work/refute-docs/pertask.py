import sqlite3,re,statistics as st,math
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
for model in ['opus','sonnet']:
  rows=[]
  for (task,) in c.execute("select distinct task from runs where source='shellbench'"):
    med={}; turns={}; solved={}
    for arm in ['candidate','default','codemode']:
      rr=c.execute("select id,cost,turns,status from runs where model=? and task=? and arm=? and exp not like '%direct'",(model,task,arm)).fetchall()
      med[arm]=st.median(r[1] for r in rr); turns[arm]=st.mean(r[2] for r in rr); solved[arm]=sum(r[3]=='solved' for r in rr)
      if arm=='candidate':
        cuts=sum(c.execute("select count(*) from calls where run=? and result like '%lines omitted. Full output:%'",(r[0],)).fetchone()[0] for r in rr)/3
    rows.append((cuts,task[:14],med['candidate']/med['default'],med['candidate']/med['codemode'],turns['candidate'],turns['default'],turns['codemode'],solved))
  rows.sort(reverse=True)
  for r in rows: print(model,f"cuts/run {r[0]:.2f} {r[1]} Rdef {r[2]:.3f} Rcm {r[3]:.3f} turns {r[4]:.1f}/{r[5]:.1f}/{r[6]:.1f}",r[7])
  g=lambda L: math.exp(st.mean(math.log(x) for x in L))
  hi=[r for r in rows if r[0]>=1]; lo=[r for r in rows if r[0]<1]
  print(model,'cut>=1 n',len(hi),'Rdef',g([r[2] for r in hi]),'Rcm',g([r[3] for r in hi]),' cut<1 n',len(lo),g([r[2] for r in lo]),g([r[3] for r in lo]))
