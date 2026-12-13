import sys;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-mcp')
from writes import *
VAL=re.compile(r'^\s*"?([\w ]+)"?: (.+)$')
for m in ['opus','sonnet']:
    hits=collections.Counter(); ex=[]
    for r in runs(m):
        T=turns(r['id']); C=calls(r['id'])
        for c in C:
            cmd=c['cmd'] or ''
            if not any(w in cmd for w in WR): continue
            later=' '.join((x['cmd'] or '') for x in C if x['turn']>c['turn'])+' '+' '.join((t['text'] or '')+(t['thinking'] or '') for t in T if t['idx']>c['turn'])
            before=' '.join((x['cmd'] or '')+(x['result'] or '') for x in C if x['turn']<c['turn'])+' '.join(s for (s,) in db.execute("select text from system where run=?",(r['id'],)))+cmd
            for s in segs(c['result']):
                if not kind(s): continue
                vals=[]
                if s.startswith('{'):
                    vals=[(k,v) for k,v in re.findall(r'"(\w+)": "([^"]{6,})"',s)]
                else:
                    for l in s.split('\n'):
                        mm=VAL.match(l)
                        if mm: vals.append((mm.group(1),mm.group(2).strip('"')))
                for k,v in vals:
                    if len(v)<6 or v in before or v not in later: continue
                    isid=bool(re.search(r'(id|Id|key|ts)$',k))
                    hits[(r['status'],'id' if isid else 'nonid')]+=1
                    if not isid: ex.append((r['id'],r['task'],r['status'],c['turn'],k,v[:60]))
    print(m,dict(hits))
    for e in ex: print('   ',e)
