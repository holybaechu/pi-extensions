import json,collections,sqlite3,sys
C=[json.loads(l) for l in open('D:/Projects/epsilon/.audit/edge3/work/edits/calls.jsonl')]
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
cat={(r[0],r[1],r[2]):r[3] for r in db.execute("select run,turn,idx,cat from calls")}
cnt=collections.Counter()
for c in C:
    ms=set(o['method'] for o in c['ops'] if o['method'] not in('py-nowrite','heredoc-other'))
    k=cat[(c['run'],c['turn'],c['idx'])]
    cnt[(k=='edit', bool(ms))]+=1
print(cnt)
mode=sys.argv[1]
if mode=='miss':
    import random;random.seed(2)
    xs=[c for c in C if cat[(c['run'],c['turn'],c['idx'])]=='edit' and not [o for o in c['ops'] if o['method'] not in('py-nowrite','heredoc-other')]]
    for c in random.sample(xs,min(10,len(xs))): print(c['run'],c['turn'],c['arm'],[o['method'] for o in c['ops']],c['cmd'][:300].replace('\n','\n'),'\n---')
if mode=='extra':
    import random;random.seed(2)
    xs=[c for c in C if cat[(c['run'],c['turn'],c['idx'])]!='edit' and [o for o in c['ops'] if o['method'] not in('py-nowrite','heredoc-other')]]
    for c in random.sample(xs,min(10,len(xs))): print(c['run'],c['turn'],c['arm'],[(o['method'],o.get('file')) for o in c['ops']],c['cmd'][:300].replace('\n','\n'),'\n---')
if mode=='other':
    xs=[(o.get('header'),c['run']) for c in C for o in c['ops'] if o['method']=='heredoc-other']
    for x in xs[:40]: print(x)
