import json,collections,sys,random
C=[json.loads(l) for l in open('D:/Projects/epsilon/.audit/edge3/work/edits/calls.jsonl')]
NON=('py-nowrite','heredoc-other','cm-py-nowrite','cm-heredoc-other')
agg=collections.defaultdict(lambda:collections.Counter())
for c in C:
    for o in c['ops']:
        if o['method'] in NON: continue
        k=(c['model'],c['arm'],o['method']); a=agg[k]; a['ops']+=1; a['raw']+=o.get('raw',0)
for k in sorted(agg): print(k,dict(agg[k]))
if len(sys.argv)>1:
    m=sys.argv[1]; random.seed(int(sys.argv[2]) if len(sys.argv)>2 else 0)
    xs=[(c,o) for c in C for o in c['ops'] if o['method']==m]
    for c,o in random.sample(xs,min(4,len(xs))):
        print('=====',c['run'],c['turn'],c['arm'],{k:v for k,v in o.items() if k not in('method',)})
        print((c['cmd'] or '')[:900])
