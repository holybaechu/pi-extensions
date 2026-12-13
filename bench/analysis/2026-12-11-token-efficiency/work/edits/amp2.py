import json,collections,re,sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/edits')
from amp import *
agg=collections.defaultdict(collections.Counter)
for run,r in R.items():
    if r['source']!='swe-rebench' or run not in full: continue
    d=full[run]
    if re.search(r"truncated|lines omitted|Full output|\[\.\.\.",d): continue
    files={}
    cur=None
    for l in d.split('\n'):
        m=re.match(r"diff --git a/(\S+)",l)
        if m: cur=m.group(1).split('/')[-1]; files[cur]=[0,0]; continue
        if cur and l.startswith('+') and not l.startswith('+++'): files[cur][0]+=len(l)-1
        if cur and l.startswith('-') and not l.startswith('---'): files[cur][1]+=len(l)-1
    g=(r['model'],r['arm']); A=agg[g]
    ops=[(c,o) for c in byrun[run] if is_edit(c) for o in real_ops(c)]
    for f,(p,m) in files.items():
        fo=[(c,o) for c,o in ops if str(o.get('file') or '').strip('\'"').split('/')[-1]==f]
        if not fo: continue
        # call chars attributed proportionally
        ch=0
        for c,o in fo:
            tot=sum(max(1,x.get('raw',0)) for x in real_ops(c)); ch+=c['arg_chars']*max(1,o.get('raw',0))/tot
        A['files']+=1; A['plus']+=p; A['minus']+=m; A['echars']+=ch; A['ess']+=sum(o.get('ess_new',0) for c,o in fo); A['nops']+=len(fo)
        A['restated']+=sum(o.get('restated_old',0)+o.get('restated_new',0) for c,o in fo)
for g in sorted(agg):
    A=agg[g]; print(g,'files',A['files'],'final +chars %d -chars %d; edit arg chars %d (%.2fx of +), ess_new %d (%.2fx), restated %d, ops/file %.1f'%(A['plus'],A['minus'],A['echars'],A['echars']/A['plus'],A['ess'],A['ess']/A['plus'],A['restated'],A['nops']/A['files']))
