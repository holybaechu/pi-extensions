import pickle, re, statistics as st
from collections import defaultdict, Counter
runs, T = pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
CUT = re.compile(r'\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^:]*: (/tmp/\S+?)\]?\s*$', re.M)
LOOK = {'nav','search','read','read+search','convert','py','git'}
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    rs=[r for r in runs.values() if r['model']==model and r['source']==src and r['arm']=='candidate' and 'direct' not in r['exp']]
    ncut=0; nxt=Counter(); per_task=defaultdict(int); look_after=0
    for r in rs:
        ts=T[r['id']]
        for i,t in enumerate(ts):
            cut=[x for x in t['calls'] if CUT.search(x['res'])]
            if not cut: continue
            ncut+=1; per_task[r['task']]+=1
            paths=[CUT.search(x['res']).group(2).rstrip(']') for x in cut]
            if i+1>=len(ts): nxt['end']+=1; continue
            n=ts[i+1]; cmds=' '.join(x['cmd'] for x in n['calls'])
            if any(p in cmds for p in paths): nxt['opens log']+=1
            elif n['prim'] in LOOK:
                # same file re-read? any token path from cut cmd appearing in next cmd
                files=set(re.findall(r'[\w./-]+\.\w{1,5}', ' '.join(x['cmd'] for x in cut)))
                if any(f in cmds for f in files if len(f)>4): nxt['look same file']+=1
                else: nxt['look other']+=1
            else: nxt[n['prim']]+=1
    print(model,src,'runs',len(rs),'cut turns',ncut,'per run %.2f'%(ncut/len(rs)),dict(nxt))
    print('   per task cuts:',dict(per_task))
