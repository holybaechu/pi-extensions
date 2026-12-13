exec(open('load.py').read())
for m in ('opus','sonnet'):
  for s in ('swe-rebench',):
    for a in ('candidate','default','codemode'):
        R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']==a]
        ch=0;n=0;ex=collections.Counter()
        for rid in R:
            for t in turns[rid]:
                for cl in calls.get((rid,t['idx']),[]):
                    cmd=cl['cmd'] or ''
                    for g in re.findall(r"\bgit\s+(\w+)",cmd): ex[g]+=1
                    if re.search(r"\bgit\s+(diff|show|log|status|stash)",cmd): ch+=len(cl['res'] or ''); n+=1
        print(m,a[:4],'git calls/run %.2f result chars/run %.0f'%(n/len(R),ch/len(R)),ex.most_common(5))
