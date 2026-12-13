# Turns whose every call is only `git status` / `git diff` (optionally with cd, --stat, paths, pipes to head/cat):
# their full turn cost (output + input of that request) is the ceiling of what a changed-files footer could remove.
import sqlite3,json,re,collections,sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
arm=sys.argv[1] if len(sys.argv)>1 else 'candidate'
PURE=re.compile(r'^\s*(cd\s+\S+\s*(&&|;)\s*)?(git\s+(--no-pager\s+)?(status|diff)\b[^;&|\n]*(\|\s*(head|tail|cat)\b[^;&|\n]*)?\s*(&&|;)?\s*)+$')
runs=db.execute("select id,model,source,cost,turns from runs where arm=? and exp not like '%direct' and source in ('swe-rebench','shellbench')",(arm,)).fetchall()
A=collections.defaultdict(collections.Counter); cost=collections.Counter(); n=collections.Counter()
for rid,model,src,c,nt in runs:
    key=(model,src); cost[key]+=c; n[key]+=1
    by=collections.defaultdict(list)
    for turn,a in db.execute("select turn,args_json from calls where run=?",(rid,)):
        j=json.loads(a); by[turn].append(j.get('command') or j.get('code') or '')
    for turn,cmds in by.items():
        if cmds and all(PURE.match(x) for x in cmds):
            # cost of the *next* request is driven by this turn's result; cost this turn's own request (output) + next request's write of the result
            tc=db.execute("select cost from turns where run=? and idx=?",(rid,turn)).fetchone()[0]
            A[key]['n']+=1; A[key]['$']+=tc; A[key]['final2']+= turn>=nt-2
for key in sorted(A):
    print(arm,key,'pure status/diff turns',A[key]['n'],'in last 2 turns',A[key]['final2'],'turn cost %.2f%% of arm'%(100*A[key]['$']/cost[key]))
