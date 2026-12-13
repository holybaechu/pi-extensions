exec(open('load.py').read())
SR=re.compile(r"sed -n '?(\d+),(\d+)p'?\s+([\w./-]+)")
for m in ('opus',):
  for s in ('swe-rebench',):
    R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']=='candidate']
    tot=0;ovl=0;rangefile=0
    for rid in R:
        T=turns[rid]
        for i,t in enumerate(T):
            for cl in calls.get((rid,t['idx']),[]):
                res=cl['res'] or ''
                if 'Full output: /tmp/pi-bash-' not in res or i+1>=len(T): continue
                tot+=1
                a=SR.findall(cl['cmd'] or ''); nx=' '.join((c2['cmd'] or '') for c2 in calls.get((rid,T[i+1]['idx']),[]))
                b=SR.findall(nx)
                fa={f.split('/')[-1] for _,_,f in a}; 
                if any(f.split('/')[-1] in fa for _,_,f in b): rangefile+=1
                hit=any(f1.split('/')[-1]==f2.split('/')[-1] and int(x2)<=int(y1) and int(y2)>=int(x1) for x1,y1,f1 in a for x2,y2,f2 in b)
                ovl+=hit
                # does the omitted count appear
                om=re.search(r"\[\.\.\. (\d+) lines omitted",res)
                print(rid,T[i+1]['idx'],'omit',om.group(1) if om else '?', 'overlap' if hit else '', '|',(cl['cmd'] or '')[:90].replace('\n',' '),'=>',nx[:110].replace('\n',' '))
    print('cuts',tot,'next sed on same file',rangefile,'range overlap',ovl)
