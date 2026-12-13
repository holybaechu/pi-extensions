import sqlite3,re,collections
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
c=collections.Counter();runs=collections.defaultdict(set)
for rid,cmd,model in db.execute("select c.run,c.cmd,r.model from calls c join runs r on r.id=c.run where r.arm='candidate' and r.source='automationbench' and c.cmd like '%shellmode %'"):
    for m in re.finditer(r'shellmode (?:--json )?\w+ \w+[^|;\n&]*(\|[^;\n&]*)?|\$\(shellmode[^)]*\)|shellmode [^;\n|]*>\s*\S+',cmd):
        s=m.group(0)
        if s.startswith('$('): k='var'
        elif re.search(r'>\s*\S+$',s) and '|' not in s: k='file'
        elif m.group(1):
            p=m.group(1)
            k='jq' if 'jq' in p else 'python' if 'python' in p else 'grep' if 'grep' in p else 'head/tail' if re.search(r'head|tail',p) else 'other:'+p[:15]
        else: k='none'
        c[(model,k)]+=1; runs[(model,k)].add(rid)
for k,v in sorted(c.items()): print(k,v,'runs',len(runs[k]))
