import sqlite3,statistics as st,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
rows=db.execute("select id,model,arm,status,cost,turns,n_calls,t_output,t_write,t_read,result_chars,c_output,c_write,c_read from runs where task='harbor-framework__harbor-1764' and exp not like '%direct'").fetchall()
from collections import defaultdict
g=defaultdict(list)
for r in rows: g[(r[1],r[2])].append(r)
for k,v in sorted(g.items()):
    print(k,'median cost %.4f'%st.median([x[4] for x in v]),'turns',st.median([x[5] for x in v]),'calls',st.median([x[6] for x in v]),'solved',sum(x[3]=='solved' for x in v),
      'out',st.median([x[7] for x in v]),'cw',st.median([x[8] for x in v]),'cr',st.median([x[9] for x in v]),'res',st.median([x[10] for x in v]),
      'c_out %.3f c_w %.3f c_r %.3f'%(st.median([x[11] for x in v]),st.median([x[12] for x in v]),st.median([x[13] for x in v])))
# chars per token estimate: for turns following single-call turns, cache_write of next turn vs result chars
rat=[]
for run, in db.execute("select id from runs where task='harbor-framework__harbor-1764' and exp not like '%direct'"):
    T={t[0]:t for t in db.execute("select idx,cache_write,output,n_calls from turns where run=?",(run,))}
    for t,(idx,cw,out,n) in T.items():
        rc=db.execute("select sum(result_chars),sum(arg_chars) from calls where run=? and turn=?",(run,idx)).fetchone()
        if idx+1 in T and rc[0] and rc[0]>5000:
            # next turn cache write ~ out tokens(this turn) + result tokens
            res_tok=T[idx+1][1]-out
            rat.append(rc[0]/res_tok)
print('chars/token for results (>5k):',st.median(rat),min(rat),max(rat),len(rat))
