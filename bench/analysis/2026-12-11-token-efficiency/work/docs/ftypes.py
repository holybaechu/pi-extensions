import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
import sqlite3,re,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
pat=re.compile(r'^(?:\s*\d+\s+)?(\.?/[^\t:]*?\.([A-Za-z0-9]{1,5}))\s*$')
files=collections.defaultdict(set)
for task,res in c.execute("select r.task,c.result from calls c join runs r on r.id=c.run where r.source='shellbench'"):
    for l in (res or '').splitlines():
        m=pat.match(l)
        if m:
            p=m.group(1)
            p=re.sub(r'^(/app/|\./|/app/data/)','',p)
            if 'node_modules' in p or p.startswith('output') or '/logs/' in p: continue
            files[task].add(p)
tot=collections.Counter()
for t in sorted(files):
    ext=collections.Counter(p.rsplit('.',1)[1].lower() for p in files[t])
    tot.update(ext)
    print(t[:30],len(files[t]),dict(ext.most_common(12)))
print(tot.most_common(30))
