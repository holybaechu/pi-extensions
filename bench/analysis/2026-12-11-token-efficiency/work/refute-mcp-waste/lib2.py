import sqlite3,re
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(20,5,0.2,4),'sonnet':(10,2.5,0.1,2)}
CPT={'opus':2.08,'sonnet':2.02}
WRITE=re.compile(r'(send|create|update|add_row|add_to|_add)')
def tools_in(cmd):
    return re.findall(r'shellmode\s+(?:--json\s+)?zapier\s+(--list|--help|\w+)',cmd or '')
def runs(model,arm,src='automationbench'):
    return c.execute("select id,cost,turns,status,task,exp from runs where model=? and arm=? and source=?",(model,arm,src)).fetchall()
def result_cost(model,chars,turn,nturns):
    o,w,r,i=PR[model]; tok=chars/CPT[model]
    later=max(nturns-turn-2,0)  # written at turn+1, read at turn+2..nturns-1
    wr = tok*w if turn+1<nturns else 0
    return (wr+tok*r*later)/1e6
