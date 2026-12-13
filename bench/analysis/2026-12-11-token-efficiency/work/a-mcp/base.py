import sqlite3,re,collections
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
PR={'opus':dict(o=20,w=5,r=0.2),'sonnet':dict(o=10,w=2.5,r=0.1)}
db=sqlite3.connect(DB,uri=True); db.row_factory=sqlite3.Row
WR={'gmail_send_email','google_calendar_create_detailed_event','google_sheets_add_row','google_sheets_update_row','helpscout_update_conversation','jira_create_issue','salesforce_contact_add_to_campaign','salesforce_opportunity_update','salesforce_task_create','slack_send_channel_message'}
TOOLRE=re.compile(r'shellmode\s+(?:--json\s+)?zapier\s+(?:--json\s+)?([a-z]\w+)')
def runs(model,arm='candidate'):
    return [dict(r) for r in db.execute("select * from runs where source='automationbench' and arm=? and model=? order by id",(arm,model))]
def turns(rid): return [dict(r) for r in db.execute("select * from turns where run=? order by idx",(rid,))]
def calls(rid): return [dict(r) for r in db.execute("select * from calls where run=? order by turn,idx",(rid,))]
# tokens per char of results, measured: regress (cw[t+1]+in[t+1]-out[t]) on result chars of turn t, t>=1
def tpc(model):
    xs=[];ys=[]
    for r in runs(model):
        T=turns(r['id']);C=calls(r['id'])
        rc=collections.Counter()
        for c in C: rc[c['turn']]+=c['result_chars'] or 0
        for t in range(1,len(T)-1):
            xs.append(rc[t]); ys.append(T[t+1]['cache_write']+T[t+1]['input']-T[t]['output'])
    n=len(xs);mx=sum(xs)/n;my=sum(ys)/n
    b=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)
    return b,my-b*mx,n
def unit(model,n,t):
    """$ per token of a result from call turn t in a run of n turns (write once, read on later requests)."""
    p=PR[model]; later=max(0,n-t-2)
    if t+1>=n: return 0
    return (p['w']+p['r']*later)/1e6
