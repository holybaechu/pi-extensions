exec(open('load.py').read())
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    byt=collections.defaultdict(list)
    for rid,r in runs.items():
        if r['model']==m and r['source']==s: byt[r['task']].append(r)
    ds=[];ns=nu=0;lower=0;detail=[]
    for tk,L in byt.items():
        S=[x for x in L if x['status']=='solved']; U=[x for x in L if x['status']!='solved']
        if not S or not U: continue
        d=st.mean(x['turns'] for x in S)-st.mean(x['turns'] for x in U); ds.append(d); ns+=len(S); nu+=len(U); lower+=d<0
        # per-arm within task
        detail.append((tk[:18],len(S),len(U),round(d,1)))
    # also candidate only
    dc=[]
    for tk,L in byt.items():
        L=[x for x in L if x['arm']=='candidate']
        S=[x for x in L if x['status']=='solved']; U=[x for x in L if x['status']!='solved']
        if S and U: dc.append(st.mean(x['turns'] for x in S)-st.mean(x['turns'] for x in U))
    print(m,s,'mixed tasks',len(ds),'solved',ns,'unsolved',nu,'mean solved-unsolved turns %+.2f'%st.mean(ds) if ds else '','tasks lower',lower, 'cand-only tasks',len(dc),'%+.2f'%st.mean(dc) if dc else '')
    print('   ',detail)
