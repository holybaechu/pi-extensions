# Per shellmode invocation text: what consumes its stdout (pipe target, redirect, capture), with or without --json.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from lib import *
INV=re.compile(r'shellmode\s+(--json\s+)?zapier\s+(--json\s+)?([a-z]\w+)([^\n|;&>]*)(\|\s*[^\n;&]*|>\s*\S+)?')
for model in ['opus','sonnet']:
    R=runs(CAND+f" and model='{model}'")
    cnt=collections.Counter()
    for r in R:
        for x in calls(r['id']):
            cmd=x['cmd'] or ''
            for m in INV.finditer(cmd):
                js=bool(m.group(1) or m.group(2)); tail=(m.group(5) or '').strip()
                pre=cmd[:m.start()]
                cap='$(' in pre[-3:] or re.search(r'=\$\($',pre) 
                if tail.startswith('|'):
                    tgt=re.match(r'\|\s*(\w+)',tail); tgt=tgt.group(1) if tgt else '?'
                    if tgt in('python3','python','node'): tgt='python/node'
                    k='pipe:'+tgt
                elif tail.startswith('>'): k='redirect:'+('devnull' if 'null' in tail else 'file')
                elif cap: k='capture'
                else: k='printed'
                cnt[(k,js)]+=1
    print('==',model)
    for (k,js),v in sorted(cnt.items(),key=lambda kv:-kv[1]): print('  %-22s json=%-5s %d'%(k,js,v))
