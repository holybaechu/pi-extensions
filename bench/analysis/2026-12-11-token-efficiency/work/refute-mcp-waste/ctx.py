import sqlite3,statistics as st,sys
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def runs(model,arm,src='automationbench'):
    return [r[0] for r in c.execute("select id from runs where model=? and arm=? and source=?",(model,arm,src))]
def turns(rid):
    return c.execute("select idx,input,output,cache_read,cache_write from turns where run=? order by idx",(rid,)).fetchall()
def rc(rid):
    d={}
    for t,ch in c.execute("select turn,sum(result_chars) from calls where run=? group by turn",(rid,)):d[t]=ch
    return d
for model in ['opus','sonnet']:
  for arm in ['candidate','default','codemode','direct']:
    rows=[];t1=[]
    for rid in runs(model,arm):
        T=turns(rid);R=rc(rid)
        for k in range(1,len(T)):
            ctx=lambda x:x[1]+x[3]+x[4]
            d=ctx(T[k])-ctx(T[k-1])-T[k-1][2]
            ch=R.get(T[k-1][0],0)
            if k==1:t1.append((d,ch))
            else: rows.append((d,ch))
    if not rows: continue
    # ratio-based: chars per token for turns>=2 with ch>500
    rat=[ch/d for d,ch in rows if ch>800 and d>0]
    # fit d = a + ch/cpt via least squares
    n=len(rows);mx=sum(r[1] for r in rows)/n;my=sum(r[0] for r in rows)/n
    b=sum((r[1]-mx)*(r[0]-my) for r in rows)/sum((r[1]-mx)**2 for r in rows);a=my-b*mx
    res1=[d-(a+ch*b) for d,ch in t1]
    print(model,arm,'n',n,'fit a=%.0f cpt=%.2f'%(a,1/b),'median ratio %.2f'%st.median(rat),'turn1 resid median %.0f p10 %.0f p90 %.0f'%(st.median(res1),sorted(res1)[len(res1)//10],sorted(res1)[9*len(res1)//10]))
