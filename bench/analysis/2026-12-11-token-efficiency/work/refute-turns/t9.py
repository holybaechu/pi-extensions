exec(open('load.py').read())
for m in ('opus','sonnet'):
  for a in ('candidate','default','codemode'):
    R=[rid for rid,r in runs.items() if r['model']==m and r['source']=='swe-rebench' and r['arm']==a]
    srch=0;hit=0
    for rid in R:
        T=turns[rid]
        for i,t in enumerate(T[:-1]):
            cl=calls.get((rid,t['idx']),[]); cmd=' '.join((x['cmd'] or '') for x in cl)
            if not re.search(r"\b(grep|rg)\b",cmd) or turn_kind(rid,t)!='look': continue
            srch+=1
            res=' '.join((x['res'] or '') for x in cl)
            hits=collections.defaultdict(set)
            for f,ln in re.findall(r"([\w./-]+\.\w+):(\d+):",res): hits[f.split('/')[-1]].add(int(ln))
            single=re.findall(r"^(\d+)[:-]",res,re.M)
            nx=' '.join((x['cmd'] or '')+' '+(x['args'] or '') for x in calls.get((rid,T[i+1]['idx']),[]))
            ok=False
            for x1,y1,f in re.findall(r"sed -n '?(\d+),(\d+)p'?\s+([\w./-]+)",nx):
                lines=hits.get(f.split('/')[-1],set()) or {int(v) for v in single}
                if any(int(x1)<=l<=int(y1) for l in lines): ok=True
            for mm in re.finditer(r'"path": "([^"]+)", "offset": (\d+), "limit": (\d+)',nx):
                f,o,l=mm.group(1),int(mm.group(2)),int(mm.group(3))
                lines=hits.get(f.split('/')[-1],set()) or {int(v) for v in single}
                if any(o<=x<=o+l for x in lines): ok=True
            hit+=ok
    print(m,a[:4],'grep turns/run %.2f'%(srch/len(R)),'followed by read covering hit /run %.2f (%.0f%%)'%(hit/len(R),100*hit/max(srch,1)))
