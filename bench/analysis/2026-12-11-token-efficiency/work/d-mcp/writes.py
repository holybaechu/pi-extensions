# Replay of every write invocation in Shellmode AutomationBench runs (E1+E2): field classes, later use, designs' savings.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from atoms import *
KTOOL={'gmail_send':'gmail_send_email','slack_send':'slack_send_channel_message','cal_create':'google_calendar_create_detailed_event',
 'sheets_row_write':('google_sheets_add_row','google_sheets_update_row'),'helpscout_update':'helpscout_update_conversation',
 'sf_task_create':'salesforce_task_create','sf_campaign_add':'salesforce_contact_add_to_campaign','sf_opp_update':'salesforce_opportunity_update','jira_create':'jira_create_issue'}
IDK=re.compile(r'(^|[._])(id|Id|key|ts|message_id|thread_id|conversation_id|row_id)$')
BSL=chr(92)
def norm(s): return re.sub(r'\s+',' ',s.replace(BSL+'n',' ').replace(BSL+'t',' ').replace(BSL,'')).strip().strip('"').lower()
DEF={'null','false','true','[]','{}','','0','default'}
def classify(p,v,cmdn,tool):
    leaf=p.split('.')[-1]
    vn=norm(v)
    if p=='success' or p in('status','invocation_id','response_uuid','count') and '.' not in p: return 'envelope'
    if IDK.search(p) and vn not in DEF: return 'echo-id' if (len(vn)>=3 and vn in cmdn) else 'id'
    if leaf in('body_html','snippet'): return 'derived'
    if vn in DEF: return 'default'
    if len(vn)>=2 and (vn in cmdn or vn[:50] in cmdn): return 'echo'
    return 'new'
def later_text(T,C,turn):
    """text of later steps: cmds of later calls, thinking and text of later turns"""
    parts=[x['cmd'] or '' for x in C if x['turn']>turn]+[(t['thinking'] or '')+' '+(t['text'] or '') for t in T if t['idx']>turn]
    return norm(' '.join(parts))
def earlier_text(r,T,C,call):
    u=' '.join(s['text'] for s in c.execute("select text from system where run=?",(r['id'],)))
    parts=[u]+[(x['cmd'] or '')+' '+(x['result'] or '') for x in C if x['turn']<call['turn']]+[(t['thinking'] or '')+' '+(t['text'] or '') for t in T if t['idx']<=call['turn']]
    return norm(' '.join(parts))
def main(verbose=False):
    out={}
    for model in ['opus','sonnet']:
        R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
        agg=collections.Counter(); uses=collections.Counter(); ex=collections.defaultdict(list); ninv=collections.Counter()
        for r in R:
            T,C=attrib(r)
            for x in C:
                cmd=x['cmd'] or ''; cmdn=norm(cmd)
                S,_=segments(x['result'])
                lt=None
                for s in S:
                    a,f=seg_atoms(s); k=kind(s,a)
                    if not k: continue
                    tn=KTOOL[k]; tn=tn if isinstance(tn,tuple) else (tn,)
                    if not any(t in cmd for t in tn): continue
                    if lt is None: lt=later_text(T,C,x['turn']); et=earlier_text(r,T,C,x)
                    ninv[k]+=1
                    segc=(len(s)+1)*x['tpc']*x['unit']
                    agg['seg$']+=segc; agg['segchars']+=len(s)+1
                    lines=s.split('\n')
                    # per atom chars approx: line length share
                    for p,v,i in a:
                        cl=classify(p,v,cmdn,k)
                        ln=len(lines[i])+1 if f=='view' else len(p.split('.')[-1])+len(v)+6
                        agg['chars:'+cl]+=ln; agg['$:'+cl]+=ln*x['tpc']*x['unit']
                        vn=norm(v)
                        if len(vn)>=4 and vn not in DEF and not re.fullmatch(r'[a-z]+',vn) and vn in lt:
                            fresh= vn not in et and vn not in cmdn
                            uses[(cl,'fresh' if fresh else 'known')]+=1
                            if fresh: ex[cl].append((r['id'],x['turn'],k,p,v[:50]))
                    agg['raw' if f=='raw' else 'view']+=1
        out[model]=(tot,agg,uses,ex,ninv)
        print('=====',model,'runs',len(R),'cost $%.3f'%tot,'write invocations',sum(ninv.values()),dict(ninv))
        print('write segment $%.4f/run = %.2f%%  chars %d'%(agg['seg$']/len(R),100*agg['seg$']/tot,agg['segchars']))
        for cl in ['envelope','id','echo-id','echo','derived','default','new']:
            print('  %-9s chars %6d  $ %.4f = %.2f%%'%(cl,agg['chars:'+cl],agg['$:'+cl],100*agg['$:'+cl]/tot))
        print('  later uses:',dict(uses))
        for cl,L in ex.items():
            print('  fresh uses of',cl,len(L))
            for e in L[:40]: print('    ',e)
    return out
if __name__=='__main__': main()
