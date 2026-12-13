exec(open('load.py').read())
FILE=re.compile(r"[\w./-]+\.(?:java|py|go|rs|ts|js|kt|md|txt|csv|json|xml|yaml|yml|html|eml|log|ics|vcf|toml|cfg|ini|sh|rb|php|c|h|cpp|tsx|jsx|scala|gradle|properties|sql|xlsx|docx|pdf)\b")
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']=='candidate']
    ncut=0; openlog=0; samefile=0; nextlook=0; nextkind=collections.Counter(); ex=[]
    for rid in R:
        T=turns[rid]
        for i,t in enumerate(T):
            for cl in calls.get((rid,t['idx']),[]):
                res=cl['res'] or ''
                mm=re.search(r"Full output: (/tmp/pi-bash-\w+\.log)",res)
                if not mm: continue
                ncut+=1
                if i+1>=len(T): nextkind['END']+=1; continue
                nx=calls.get((rid,T[i+1]['idx']),[])
                nxcmd=' '.join((c2['cmd'] or '') for c2 in nx)
                k=turn_kind(rid,T[i+1]); nextkind[k]+=1
                if mm.group(1) in nxcmd or 'pi-bash-' in nxcmd: openlog+=1
                elif k=='look' and set(FILE.findall(cl['cmd'] or ''))&set(FILE.findall(nxcmd)): samefile+=1
                if len(ex)<4 and m=='opus' and s=='swe-rebench': ex.append((rid,T[i+1]['idx'],(cl['cmd'] or '')[:120],'->',nxcmd[:120]))
    print(m,s,'runs',len(R),'cuts',ncut,'open log',openlog,'same-file look',samefile,'next kinds',dict(nextkind))
    for e in ex: print('   ',e)
