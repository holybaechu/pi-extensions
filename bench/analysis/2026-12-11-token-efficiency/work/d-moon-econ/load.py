import sqlite3, re, collections
DB='D:/Projects/epsilon/.audit/edge3/edge3.db'
P={'opus':dict(out=20,w=5,r=0.2,i=4),'sonnet':dict(out=10,w=2.5,r=0.1,i=2)}
def con(): return sqlite3.connect('file:'+DB+'?mode=ro',uri=True)
def runs(c,arm='candidate',sources=('swe-rebench','shellbench'),exp_like='confirm-%-stock-pi'):
    q="select id,model,source,task,status,cost,turns from runs where arm=? and exp like ? and exp not like '%%direct' and source in (%s)"%','.join('?'*len(sources))
    return c.execute(q,(arm,exp_like)+tuple(sources)).fetchall()
def calls(c,rid):
    return c.execute("select turn,idx,tool,cmd,args_json,arg_chars,result,result_chars from calls where run=? order by turn,idx",(rid,)).fetchall()
def turns(c,rid):
    return c.execute("select idx,input,output,cache_read,cache_write,cost,c_output,c_read,c_write,n_calls,stop,thinking_chars,text_chars,call_chars,text from turns where run=? order by idx",(rid,)).fetchall()
def user(c,rid):
    r=c.execute("select text from system where run=? and section='user'",(rid,)).fetchone(); return r[0] if r else ''
