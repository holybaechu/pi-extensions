import sqlite3,os,json,collections,re
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
rows=db.execute("select id,exp,model,arm,task,rep,status,cost,trial_dir from runs where source='automationbench'").fetchall()
def calls_text(rid):
    return '\n'.join((c or '')+'\n'+(a or '')+'\n'+(r or '') for c,a,r in db.execute("select cmd,args_json,result from calls where run=?",(rid,)))
out=[];tab=collections.Counter()
for rid,exp,model,arm,task,rep,st,cost,td in rows:
    a=json.load(open(os.path.join(td,'verifier/assertion_results.json')))
    fails=[x for x in a['assertion_results'] if not x['passed'] and not x.get('excluded')]
    ft={x['type'] for x in fails}
    txt=calls_text(rid)
    E='E2' if exp.endswith('direct') else 'E1'
    if st=='solved': cause='solved'
    elif task=='hr-5058':
        cause='id-not-found' if 'ss_discipline' not in txt else 'found-but-failed'
    elif task=='marketing-1135':
        found='ss_ptnr' in txt
        cause=('found-but-failed:' + ','.join(sorted({f['type'].split('_with')[0]+':'+str(list(f['params'].values())[-1]) for f in fails}))[:150]) if found else 'id-not-found'
    elif task=='finance-4066': cause='judgment:renewal-window/total'
    elif task=='operations-1391': cause='judgment:rejected-requests' if any('calendar' in f['type'] for f in fails) else 'other'
    elif task=='sales-1116': cause='wording:QBR-missing-in-opp-description'
    elif task=='support-1574':
        cause='judgment:no-jira-for-outdated(API)'+('+sheet-rows-missing' if 'google_sheets_row_exists' in ft else '')
    elif task=='sales-4':
        cause='judgment:campaign-members '+','.join(sorted(f['type'].replace('salesforce_campaign_member_','')+':'+f['params']['contact_id'][-1] for f in fails))
    else: cause='?'
    out.append(dict(id=rid,E=E,model=model,arm=arm,task=task,rep=rep,cause=cause,cost=cost))
    tab[(task,model,cause,arm+'/'+E)]+=1
json.dump(out,open('classify.json','w'))
cur=None
for k in sorted(tab):
    print(k,tab[k])
