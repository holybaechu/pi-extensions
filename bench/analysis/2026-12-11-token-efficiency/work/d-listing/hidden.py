"""Exact-N head events on listings: what came next; core files (named in >=50% of solved runs' commands, any arm)
that a run never saw in any output nor named; did a self-cut listing hide them; would the digest have shown them under the cap."""
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-listing')
from lib import *
c=db()
ev=json.load(open('D:/Projects/epsilon/.audit/edge3/work/d-listing/st_events.json'))
runs=c.execute("select id,model,arm,source,task,status from runs where exp not like '%direct' and source!='automationbench'").fetchall()
info={r[0]:r for r in runs}
calls=collections.defaultdict(list)
for run,turn,idx,cmd,aj,res in c.execute("select c.run,c.turn,c.idx,c.cmd,c.args_json,c.result from calls c join runs r on r.id=c.run where r.exp not like '%direct' and r.source!='automationbench' order by c.run,c.turn,c.idx"):
    calls[run].append((turn,idx,(cmd or '')+'\n'+(aj or '' if not cmd else ''),res or ''))
def bn(p): return p.rstrip('/').rsplit('/',1)[-1]
# universe per task: all path lines in any result, any run
uni=collections.defaultdict(dict)
for run,(rid,model,arm,source,task,st) in info.items():
    for t,i,cmd,res in calls[run]:
        for l in res.split('\n'):
            if is_path(l):
                p=l.strip(); b=bn(p)
                if EXT.search(b) and len(b)>=6: uni[task].setdefault(b,p)
# core files per task: named in commands by >=50% of solved runs (any arm)
core={}
for task in uni:
    sr=[r for r in info.values() if r[4]==task and r[5]=='solved']
    cnt=collections.Counter()
    for r in sr:
        text='\n'.join(cmd for t,i,cmd,res in calls[r[0]])
        for b in uni[task]:
            if b in text: cnt[b]+=1
    core[task]={b for b,k in cnt.items() if len(sr) and k>=0.5*len(sr)}
# per run: core files never seen (not in any output, not in any cmd)
out=collections.defaultdict(collections.Counter); miss=[]
ex_runs={e['run'] for e in ev if e['kind']=='list' and e['op']=='head' and e['full']}
for run,(rid,model,arm,source,task,st) in info.items():
    if source!='shellbench': continue
    alltext='\n'.join(cmd+'\n'+res for t,i,cmd,res in calls[run])
    unseen=[b for b in core[task] if b not in alltext]
    g=(model,arm); out[g]['runs']+=1; out[g]['runs_unseen']+=bool(unseen); out[g]['unsolved_unseen']+=bool(unseen and st=='unsolved')
    out[g]['runs_exN']+=run in ex_runs; out[g]['exN_unseen']+= bool(unseen) and run in ex_runs
    if unseen: miss.append((model,arm,run,task[:22],st,run in ex_runs,len(core[task]),unseen[:4]))
for g in sorted(out): print(g,dict(out[g]))
print('\nruns with core files never seen:')
for m in sorted(miss): print(m)
# what next after exact-N list head
nxt=collections.defaultdict(collections.Counter)
for e in ev:
    if not(e['kind']=='list' and e['op']=='head' and e['full']): continue
    cl=calls[e['run']]; k=[n for n,(t,i,cmd,res) in enumerate(cl) if t==e['turn'] and i==e['idx']][0]
    same=cl[k][2]; later=' '.join(cmd for t,i,cmd,res in cl[k+1:k+3])
    if 'wc -l' in same: tag='count_same_call'
    elif re.search(r'(find|ls)[^\n]*\|\s*(tail\s+-n\s*\+|sed\s+-n)',later): tag='next_page'
    elif re.search(r'\b(find|ls|tree)\b',later): tag='other_listing_next'
    else: tag='no_listing_next'
    nxt[(e['model'],e['source'],e['arm'])][tag]+=1
print()
for g in sorted(nxt): print(g,dict(nxt[g]))
