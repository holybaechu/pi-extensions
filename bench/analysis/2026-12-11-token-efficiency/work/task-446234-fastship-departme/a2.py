import sqlite3,re,statistics as S
from collections import defaultdict
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
def cls(l):
    s=l.strip()
    if re.match(r'^(\./|data/|\./data)',s) or re.search(r'route_logs/|audit_exports/may_review|desk_notes/fst',s) and len(s)<80: return 'listing'
    if 'informational and does not override' in s or 'route desk note' in s or 'human draft total' in s or re.match(r'^\d+ audit_exports',s): return 'decoy'
    if (chr(92)+'0' in s) : return 'pdfjunk'
    if re.match(r'^(Tracking|Desc|Dept|Amount|Note|freight|fuel surcharge|D\d+|R\?055220|[A-Z]-?\d+)$',s): return 'pdfjunk'
    return 'useful'
agg=defaultdict(lambda: defaultdict(list))
for id,model,arm,nt,cost in db.execute("select id,model,arm,turns,cost from runs where task like '446234%' and exp not like '%direct' order by model,arm,rep").fetchall():
    po,pw,pr=P[model]
    ch=defaultdict(int); cc=defaultdict(float)
    for t,rc,res in db.execute("select turn,result_chars,result from calls where run=?",(id,)):
        later=nt-1-t
        f=(pw+pr*max(later-1,0))/1e6/2.4
        for l in (res or '').split('\n'):
            k=cls(l); ch[k]+=len(l)+1; cc[k]+=(len(l)+1)*f
    tot=sum(cc.values())
    print(id,model,arm,'$%.4f'%cost, ' '.join('%s %d/$%.4f(%.1f%%)'%(k,ch[k],cc[k],100*cc[k]/cost) for k in ['listing','decoy','pdfjunk','useful']))
    for k in ['listing','decoy','pdfjunk','useful']: agg[(model,arm)][k].append(cc[k]/cost*100)
for k,v in agg.items(): print(k,{a:round(S.median(b),1) for a,b in v.items()})
