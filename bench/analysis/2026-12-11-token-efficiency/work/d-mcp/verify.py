# Natural experiment: after a write whose result the model suppressed vs saw, how often does a later read of the same family follow?
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from writes import *
FAM={'gmail_send_email':'gmail','slack_send_channel_message':'slack','google_calendar_create_detailed_event':'cal','google_sheets_add_row':'sheets','google_sheets_update_row':'sheets',
 'helpscout_update_conversation':'helpscout','salesforce_task_create':'sf','salesforce_contact_add_to_campaign':'sf','salesforce_opportunity_update':'sf','jira_create_issue':'jira'}
READS={'gmail':r'gmail_find_email|gmail_get|gmail_list','slack':r'slack_list|slack_find','cal':r'google_calendar_find_event','sheets':r'google_sheets_(find_many_rows|get_many_rows|lookup_row|get_spreadsheet)','helpscout':r'helpscout_get','sf':r'salesforce_(query|find)','jira':r'jira_find|jira_get'}
SUPP=re.compile(r'>\s*/dev/null|\|\s*(head|tail|grep|jq|wc|cut)|>\s*/tmp|>\s*\S+\.json|\$\(\s*shellmode')
for model in ['opus','sonnet']:
    R=runs(CAND+f" and model='{model}'")
    st=collections.Counter(); ex=[]
    for r in R:
        C=calls(r['id'])
        for x in C:
            cmd=x['cmd'] or ''
            fams=set(FAM[t] for t in FAM if t in cmd)
            if not fams: continue
            # suppressed if every write tool mention is followed on same line by a suppressor (approx: line-level)
            wl=[l for l in cmd.split('\n') if any(t in l for t in FAM)]
            fn=[m for m in re.findall(r'(\w+)\s*\(\)\s*\{[^}]*\}',cmd)]
            supp=all(SUPP.search(l) for l in wl)
            for fam in fams:
                later=[y for y in C if y['turn']>x['turn'] and re.search(READS[fam],y['cmd'] or '')]
                samecall=re.search(READS[fam],cmd.split(next(t for t in FAM if t in cmd and FAM[t]==fam),1)[1]) is not None
                st[(supp,'n')]+=1; st[(supp,'later_read')]+=bool(later); st[(supp,'same_call_read_after')]+=samecall
                if supp and (later or samecall) and len(ex)<8: ex.append((r['id'],x['turn'],fam,(later[0]['cmd'] if later else '')[:120].replace('\n',' ')))
    print('==',model)
    for s in (False,True): print('  suppressed=%s writes-calls %d  later read same family %d  read later in same call %d'%(s,st[(s,'n')],st[(s,'later_read')],st[(s,'same_call_read_after')]))
    for e in ex: print('   ',e)
