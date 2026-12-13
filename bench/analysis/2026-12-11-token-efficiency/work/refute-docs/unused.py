import sqlite3,re,collections,os
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(5,0.2),'sonnet':(2.5,0.1)}
H=re.compile(r'^(?:={2,3}|==>|##) ?(\S[^\n]*?)(?: ?(?:===|<==))?$',re.M)
for model in ['opus','sonnet']:
  for arm in ['candidate','default']:
    runs=c.execute("select id,turns,cost from runs where model=? and source='shellbench' and arm=? and exp not like '%direct'",(model,arm)).fetchall()
    tot=sum(r[2] for r in runs); used=unused=0; nb=nu=0
    for rid,turns,cost in runs:
      calls=c.execute("select turn,cmd,args_json,result from calls where run=? order by turn,idx",(rid,)).fetchall()
      later_text={}
      tt=c.execute("select idx,coalesce(thinking,'')||coalesce(text,'') from turns where run=? order by idx",(rid,)).fetchall()
      for t,cmd,args,res in calls:
        if not res: continue
        ms=list(H.finditer(res))
        if len(ms)<2: continue
        k=(P[model][0]+P[model][1]*max(0,turns-t-2))/1e6/2.2
        # later material: thinking/text from turn t+1 on, plus cmds/args of later calls
        later=' '.join(x[1] for x in tt if x[0]>t)+' '.join((x[1] or '')+(x[2] or '') for x in calls if x[0]>t)
        for i,m in enumerate(ms):
          end=ms[i+1].start() if i+1<len(ms) else len(res)
          blk=end-m.start()
          name=os.path.basename(m.group(1).strip().rstrip('=').strip())
          stem=os.path.splitext(name)[0]
          nb+=1
          if name in later or (len(stem)>6 and stem in later): used+=blk*k
          else: unused+=blk*k; nu+=1
    print(model,arm,f"file blocks/run {nb/36:.1f} unreferenced {nu/36:.1f}; block cost used {used/tot*100:.1f}% unreferenced {unused/tot*100:.1f}%")
