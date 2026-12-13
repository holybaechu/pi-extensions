import sys;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-mcp')
from base import *
pat=collections.Counter(); ex=collections.defaultdict(list)
for m in ['opus','sonnet']:
    for r in runs(m):
        for c in calls(r['id']):
            cmd=c['cmd'] or ''
            for line in cmd.split('\n'):
                for w in WR:
                    if w in line:
                        tail=line[line.index(w):]
                        k=('jq' if re.search(r'\|\s*jq',tail) else 'python' if re.search(r'\|\s*python',tail) else 'devnull' if '>/dev/null' in tail or '> /dev/null' in tail else 'file' if re.search(r'>\s*\S',tail) else 'head/grep' if re.search(r'\|\s*(head|grep|tail|cut)',tail) else 'subst' if '$(' in line[:line.index(w)] else 'plain')
                        pat[(m,k)]+=1
                        if k in('jq','python','subst') : ex[(m,k)].append((r['id'],r['status'],tail[:150]))
for k,v in sorted(pat.items()): print(k,v)
for k,v in ex.items():
    print(k); [print('   ',e) for e in v[:8]]
