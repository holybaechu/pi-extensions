import sqlite3,collections,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
for m in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    g=collections.defaultdict(list)
    for (rid,) in db.execute("select id from runs where exp not like '%direct' and model=? and arm=? and source!='automationbench'",(m,arm)):
      prev={}
      for t,err,ex,rc,res in db.execute("select turn,is_error,exit_code,result_chars,result from calls where run=?",(rid,)):
        p=prev.setdefault(t,{'err':0,'cut':0,'rc':0})
        p['err']|=bool(err) or (ex not in (None,0))
        p['cut']|='omitted. Full output' in (res or '')
        p['rc']+=rc or 0
      for idx,o,cc,nc,tx,thc in db.execute("select idx,output,call_chars,n_calls,text_chars,thinking_chars from turns where run=? order by idx",(rid,)):
        th=max(o-65*nc-0.41*cc-0.38*tx,0) if thc>0 else 0
        p=prev.get(idx-1)
        if p is None: k='first' if idx==0 else 'nocalls'
        elif p['cut']: k='cut'
        elif p['err']: k='err'
        elif p['rc']>10000: k='large'
        elif p['rc']<200: k='tiny'
        else: k='normal'
        g[k].append(th)
        g['final' if nc==0 else 'mid'].append(th)
    print(m,arm,' '.join('%s n%d %.0f'%(k,len(v),st.mean(v)) for k,v in sorted(g.items())))
