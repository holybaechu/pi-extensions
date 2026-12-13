import sys,pickle; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-edits')
from common import *
EDIT=pickle.load(open('edit_calls.pkl','rb'))
FAIL=re.compile(r"Traceback \(most recent|AssertionError|Could not find|not found in|No such file or directory|syntax error|unexpected EOF|here-document|Script error|is not defined|is not a function|Found \d+ occurrences|NOT FOUND|ValueError: substring not found",re.I)
byrun=collections.defaultdict(list)
for run,turn,idx,tool,cmd,aj,res,err,ec,rc in db.execute("select run,turn,idx,tool,cmd,args_json,result,is_error,exit_code,result_chars from calls order by run,turn,idx"):
    if run in RUNS: byrun[run].append(dict(turn=turn,idx=idx,tool=tool,cmd=cmd or aj,res=res or '',err=err,ec=ec,rc=rc,e=(run,turn,idx) in EDIT))
G=collections.defaultdict(collections.Counter); ex=collections.defaultdict(list)
for run,cl in byrun.items():
    R=RUNS[run]; g=(R['model'],R['source'],R['arm'])
    for i,c in enumerate(cl):
        if not c['e']: continue
        G[g]['edits']+=1
        # failure: the edit part errored. look only at first 1500 chars of result to avoid test output
        head=c['res'][:1500]
        if FAIL.search(head) or (c['tool'] in('edit','write') and c['err']):
            G[g]['fail?']+=1; ex[g].append((run,c['turn'],FAIL.search(head).group(0) if FAIL.search(head) else 'err'))
        # in-call verification
        if re.search(r"git diff|git --no-pager diff",c['cmd']): G[g]['incall_gitdiff']+=1
        # next call in a later turn
        nxt=next((d for d in cl[i+1:] if d['turn']>c['turn']),None)
        if nxt and not nxt['e']:
            files=set(re.findall(r"[\w/.-]+\.(?:py|java|go|rs|ts|js|tsx|md|txt|csv|json|html|yaml|yml|kt|rb|toml|xml|sh)\b",c['cmd']))
            base={f.split('/')[-1] for f in files}
            nc=nxt['cmd']
            if re.search(r"git (--no-pager )?diff",nc): G[g]['next_gitdiff']+=1
            elif (re.search(r"^\s*(cd [^;&]+[;&]+\s*)?(cat|sed -n|head|tail|nl|grep|awk)\b",nc) or nxt['tool']=='read') and any(b in nc for b in base): G[g]['next_reread']+=1
for g in sorted(G):
    print(g,dict(G[g]))
    if G[g]['fail?'] and g[2]!='codemode': print('   ',ex[g][:8])
