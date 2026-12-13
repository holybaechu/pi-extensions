exec(open('load.py').read())
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']=='codemode']
    ops=0;scr=0;edtest=0
    for rid in R:
        for t in turns[rid]:
            for cl in calls.get((rid,t['idx']),[]):
                scr+=1; n=len(re.findall(r"tools\.\w+\(",cl['cmd'] or '')); ops+=n
                if re.search(r"tools\.(edit|write)\(",cl['cmd'] or '') and TEST.search(cl['cmd'] or ''): edtest+=1
    n=len(R); print(m,s,'ops/run %.1f scripts/run %.1f ops/script %.2f edit+test scripts/run %.2f'%(ops/n,scr/n,ops/scr,edtest/n))
