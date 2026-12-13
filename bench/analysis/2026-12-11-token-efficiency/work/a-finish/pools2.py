import json, statistics as st
d=json.load(open('D:/Projects/epsilon/.audit/edge3/work/a-finish/pool.json'))
W={'opus':5,'sonnet':2.5}
cells={}
for rid,m,src,exp,cost,f in d:
    key=(m,src[:3]+('-E2' if 'direct' in exp else ''))
    cells.setdefault(key,[]).append((rid,cost,f))
for k,v in sorted(cells.items()):
    C=sum(c for _,c,_ in v); n=len(v); nf=sum(1 for *_,f in v if f is None)
    S=lambda fn: 100*sum(fn(f) for _,_,f in v if f)/C
    def txt(f): return f['out']*f['tc']/max(1,f['tc']+f['th'])
    def thk(f): return f['out']-txt(f)
    def ttok(f): return f['outtok']*f['tc']/max(1,f['tc']+f['th'])
    F=S(lambda f:f['F']); rd=S(lambda f:f['rd']); wr=S(lambda f:f['wr']); ci=S(lambda f:f['cin'])
    tx=S(txt); th=S(thk); tw=S(lambda f: ttok(f)*W[k[0]]/1e6)
    prm=100*st.mean(f['F']/c for _,c,f in v if f)
    medtc=st.median(f['tc'] for *_,f in v if f)
    print(k,f"n={n} noStop={nf} $/run={C/n:.4f} F={F:.2f} (perrun {prm:.2f}) read={rd:.2f} write={wr:.2f} uncachedIn={ci:.2f} text={tx:.2f} think={th:.2f} textCW={tw:.2f} medTextChars={medtc}")
