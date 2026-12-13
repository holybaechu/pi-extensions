# From --help outputs, learn alias flags and required flags per tool; measure list chars spent on alias flags and help-trigger causes
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from dup import *
alias=collections.defaultdict(set); req=collections.defaultdict(set); defaults=collections.defaultdict(dict); seen_tools=set()
allc=c.execute("select calls.* from calls join runs on runs.id=calls.run where source='automationbench' and arm in ('candidate')").fetchall()
for x in allc:
    res=x['result'] or ''
    for m in re.finditer(r'Usage: shellmode zapier \[--json\] (\w+) \[flags\]\nFlags:\n((?:  .*\n?)*)',res):
        t=m.group(1); seen_tools.add(t)
        for l in m.group(2).split('\n'):
            f=re.match(r'\s+--(\w+) <\w+>(?: \(default ([^)]*)\))?\s+(.*)',l)
            if not f: continue
            if f.group(3).startswith('Alias for'): alias[t].add(f.group(1))
            if '(required)' in f.group(3): req[t].add(f.group(1))
            if f.group(2): defaults[t][f.group(1)]=f.group(2)
print('tools with help seen',len(seen_tools))
for t in sorted(seen_tools): print(' ',t,'alias',sorted(alias[t]),'req',sorted(req[t]),'defaults',defaults[t])
# list chars on alias flags
tot=0; al=0
for x in allc:
    if not re.search(r'zapier --list',x['cmd'] or ''): continue
    for l in (x['result'] or '').split('\n'):
        m=re.match(r'^(\w+) (.*): ',l)
        if not m: continue
        t=m.group(1); tot+=len(l)+1
        for a in alias.get(t,()):
            mm=re.search(r'\[--'+a+r' <\w+>\] ?',l)
            if mm: al+=len(mm.group(0))
print('list chars',tot,'alias-flag chars',al,'%.1f%%'%(100*al/tot))
