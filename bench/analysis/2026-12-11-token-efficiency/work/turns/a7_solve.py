import pickle, statistics as st
runs,T=pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
E1=[r for r in runs.values() if 'direct' not in r['exp']]
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench','automationbench'):
    for arms in (('candidate',),('candidate','default','codemode')):
        rs=[r for r in E1 if r['model']==model and r['source']==src and r['arm'] in arms]
        tasks={r['task'] for r in rs}; ds=[];du=[]; cs=[];cu=[]; mixed=0; per=[]
        for t in tasks:
            g=[r for r in rs if r['task']==t]
            if len({r['status'] for r in g})<2: continue
            mixed+=1; mt=st.mean(r['turns'] for r in g); mc=st.mean(r['cost'] for r in g)
            s=[r['turns']-mt for r in g if r['status']=='solved']; u=[r['turns']-mt for r in g if r['status']!='solved']
            ds+=s; du+=u; per.append(st.mean(s)-st.mean(u))
            cs+=[r['cost']/mc for r in g if r['status']=='solved']; cu+=[r['cost']/mc for r in g if r['status']!='solved']
        if not mixed: print(model,src,arms,'no mixed tasks'); continue
        print(f'{model} {src:15} {"+".join(a[:4] for a in arms):14} mixed tasks {mixed} runs s/u {len(ds)}/{len(du)} | demeaned turns solved {st.mean(ds):+.2f} unsolved {st.mean(du):+.2f} | per-task diff s-u mean {st.mean(per):+.2f}, tasks s<u {sum(p<0 for p in per)}/{len(per)} | cost ratio solved {st.mean(cs):.2f} unsolved {st.mean(cu):.2f}')
