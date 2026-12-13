import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
import json,collections
ev=json.load(open('D:/Projects/epsilon/.audit/edge3/work/d-cap/events.json'))
G=collections.defaultdict(list)
for e in ev:
    k=(e['model'],e['source'],'code' if e['source']=='swe-rebench' else ('docs-extract' if e['cls'] in ('extract','binary') else 'docs-dump'))
    G[k].append(e)
print('model source class | cuts | refetch<=2 turns | via saved file | pure-refetch turns/cut | refetch chars/cut | overlap share | est. omitted bytes/cut')
for k,L in sorted(G.items()):
    n=len(L); hit=sum(any(f['kind'] in ('refetch','log') for f in e['fol']) for e in L)
    log=sum(any(f['kind']=='log' for f in e['fol']) for e in L)
    turns=sum(len(set(f['turn'] for f in e['fol'] if f['kind'] in ('refetch','log') and f['turn_all'])) for e in L)/n
    ch=sum(sum(f['rc'] for f in e['fol'] if f['kind'] in ('refetch','log')) for e in L)/n
    rep=sum(sum(f['rep'] for f in e['fol'] if f['kind'] in ('refetch','log')) for e in L)/max(1,n*ch)
    om=sum(min(e['om_bytes'],51200-e['rc']) for e in L)/n
    print(k,n,f"{hit}/{n}",f"{log}/{n}",f"{turns:.2f}",int(ch),f"{rep:.2f}",int(om))
