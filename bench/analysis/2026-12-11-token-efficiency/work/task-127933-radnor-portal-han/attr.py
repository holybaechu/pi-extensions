import sqlite3,re,collections,statistics as S
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
NOISE=r'team_clips|row_observations|row_receipts|field_memos|saved_row_cards|reviewer_mail|row_\*'
def cat(cmd,tool):
    c=cmd or ''
    if tool=='write' or '/app/output' in c and ('mkdir -p /app/output' in c or 'cat >' in c or 'open(' in c and "'w'" in c or 'tools.write' in c): return 'write'
    if re.search(NOISE,c): return 'noise'
    if re.search(r'\bfind \.|find /|ls -la?R?\b.*$|du -sh',c) and not re.search(r'portal_exports|logs/|messages|maintenance|workbooks|portal_pages|calendar',c): return 'listing'
    if re.search(r'portal_exports|logs/|messages|maintenance|workbooks|portal_pages|calendar|review_notes|reports|handoff|browser|xlsx|/tmp/x',c): return 'core'
    return 'other'
rows=db.execute("select id,model,arm,status,cost from runs where task like '127933%' and exp not like '%direct' order by model,arm,rep").fetchall()
agg=collections.defaultdict(lambda: collections.defaultdict(list))
for rid,model,arm,st,cost in rows:
    po,pw,pr=P[model]
    T=db.execute("select idx,output,cache_write,cache_read,cost from turns where run=? order by idx",(rid,)).fetchall()
    n=len(T)
    per=collections.Counter()
    prefix=T[0][4]-T[0][1]*po/1e6  # first request input
    per['prefix']+=prefix
    for k,(idx,out,cw,cr,c) in enumerate(T):
        calls=db.execute("select tool,coalesce(cmd,args_json),arg_chars,result_chars from calls where run=? and turn=?",(rid,idx)).fetchall()
        if not calls:
            per['final_msg']+=out*po/1e6; continue
        ta=sum(x[2] for x in calls) or 1
        tr=sum(x[3] for x in calls) or 1
        rtok = (T[k+1][2]-out) if k+1<n else 0
        later=n-k-2
        for tool,cmd,ac,rc in calls:
            ct=cat(cmd,tool)
            per[ct]+= out*po/1e6*ac/ta
            rt=rtok*rc/tr
            per[ct]+= rt*pw/1e6 + rt*max(later,0)*pr/1e6
        # cache reads of history are attributed per result already; remaining read cost of prefix/turn overhead
    tot=sum(per.values())
    print(rid,model,arm,st,'cost %.4f attributed %.4f'%(cost,tot),' '.join('%s=%.4f'%(k,v) for k,v in sorted(per.items())))
    for k,v in per.items(): agg[(model,arm)][k].append(v)
print()
for key,d in agg.items():
    print(key,' '.join('%s=%.4f'%(k,S.mean(v)) for k,v in sorted(d.items())))
