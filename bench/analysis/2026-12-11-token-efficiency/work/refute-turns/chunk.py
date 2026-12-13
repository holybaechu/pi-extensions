exec(open('load.py').read())
CUT=re.compile(r"\[\.\.\. \d+ (lines|bytes|characters)[^\]]*omitted[^\]]*Full output: ")
CUT2=re.compile(r"Full output: /tmp/pi-bash-")
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    for a in ('candidate','default','codemode'):
        R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']==a]
        bins=collections.Counter(); cuts=0; nlook=0; lines8=0; tot=0
        for rid in R:
            for t in turns[rid]:
                for cl in calls.get((rid,t['idx']),[]):
                    if call_kind(cl)!='look': continue
                    res=cl['res'] or ''; nlook+=1; tot+=len(res)
                    iscut=bool(CUT2.search(res)) or 'truncated' in res[-300:].lower()
                    if iscut: cuts+=1; continue
                    L=len(res); b=min(L//2000,10); bins[b]+=1
        n=len(R)
        print(m,s,a[:4],'runs',n,'look/run %.2f'%(nlook/n),'cut/run %.2f'%(cuts/n),'chars/run %.0f'%(tot/n),'uncut bins/run 0-2K..>20K:',' '.join('%.2f'%(bins[b]/n) for b in range(11)))
