import sqlite3,statistics as st
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
rows=db.execute("select id,model,arm,status,cost,turns,n_calls,c_output,c_write,c_read,t_output,t_write,t_read,result_chars,thinking_chars,text_chars,system_chars,tools_chars from runs where task='HKUDS__nanobot-4129' and exp not like '%direct' order by model,arm,rep").fetchall()
for r in rows: print(r)
print()
from collections import defaultdict
g=defaultdict(list)
for r in rows: g[(r[1],r[2])].append(r)
for k,v in g.items():
    print(k,'med cost %.4f'%st.median([x[4] for x in v]),'med turns',st.median([x[5] for x in v]),'solved',sum(x[3]=='solved' for x in v),
      'med out',st.median([x[10] for x in v]),'med write',st.median([x[11] for x in v]),'med read',st.median([x[12] for x in v]),'mean %.4f'%st.mean([x[4] for x in v]))
# arg chars by call per run
print()
for r in rows:
    cs=db.execute("select turn,arg_chars,result_chars,is_error,cmd from calls where run=?",(r[0],)).fetchall()
    args=sum(c[1] for c in cs); res=sum(c[2] for c in cs)
    big=[(c[0],c[2]) for c in cs if c[2]>15000]
    err=[c[0] for c in cs if c[3]]
    print(r[0],r[1],r[2],r[3],'args',args,'res',res,'big',big,'err',err)
