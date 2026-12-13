import sqlite3,collections,re,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
pats={'redir':re.compile(r'\s*\d?>&\d|\s*2>\s*/dev/null|\s*>\s*/dev/null'),'cap':re.compile(r'\s*\|\s*(head|tail)(\s+-n?\s*\d+|\s+-\d+)?'),'echo_sep':re.compile(r'echo\s+["\']?[-=#]{2,}[^;&\n]*["\']?\s*(;|&&)?'),'heredoc_wrap':re.compile(r"<<\s*-?'?\"?(\w+)'?\"?|\n(EOF|PY|PYEOF|EOF2)\b")}
for m in ('opus','sonnet'):
 for src in ('swe-rebench','shellbench'):
  for arm in ('candidate','default'):
    runs=db.execute("select id,cost from runs where exp not like '%direct' and model=? and arm=? and source=?",(m,arm,src)).fetchall()
    cost=sum(c for _,c in runs);a=collections.Counter()
    for rid,_ in runs:
      for tool,cmd,aj in db.execute("select tool,cmd,args_json from calls where run=?",(rid,)):
        aj=aj or '';a['json']+=len(aj)
        try: d=json.loads(aj)
        except: continue
        raw=sum(len(v) for v in d.values() if isinstance(v,str))
        a['esc']+=len(aj)-raw-sum(len(k)+6 for k in d)  # approx keys+quotes
        a['keys']+=sum(len(k)+6 for k in d)
        if tool=='bash':
          for k,p in pats.items(): a[k]+=sum(len(x.group(0)) for x in p.finditer(cmd or ''))
    f=0.41*P[m]/cost
    print(m,src[:5],arm[:5],' '.join('%s %.2f%%'%(k,100*a[k]*f) for k in ('json','esc','keys','redir','cap','echo_sep','heredoc_wrap')))
