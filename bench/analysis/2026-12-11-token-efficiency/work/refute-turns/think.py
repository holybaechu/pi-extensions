exec(open('load.py').read())
c2=sqlite3.connect(DB,uri=True)
pat=re.compile(r"10\s?KB|10\s?KiB|256 lines|truncat|cut off|omitted|output (limit|cap)|smaller chunk|in chunks|too long|keep (it|output) (short|small)",re.I)
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    for a in ('candidate','default','codemode'):
        R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']==a]
        hits=0; ex=[]
        for rid in R:
            for (th,) in c2.execute('select thinking from turns where run=?',(rid,)):
                for mm in pat.finditer(th or ''):
                    hits+=1
                    if len(ex)<3: ex.append((rid,(th[max(0,mm.start()-80):mm.end()+60]).replace('\n',' ')))
        print(m,s,a[:4],'hits/run %.2f'%(hits/len(R)))
        if a=='candidate' and m=='opus':
            for e in ex: print('   ',e)
