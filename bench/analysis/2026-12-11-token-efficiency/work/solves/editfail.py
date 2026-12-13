# Edit failures per arm (coding E1): calls that modify files and whose result signals failure.
import sqlite3,re,collections,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
WRITE=re.compile(r"(cat\s*>|sed -i|perl -pi|open\([^)]*['\"]w['\"]|write_text|writeFileSync|tools\.(write|edit)\(|git apply|patch -p|\.replace\()")
FAIL=re.compile(r"Could not find|not found in|AssertionError|Traceback \(most recent|No such file|did not match|oldText|patch does not apply|SyntaxError|ValueError: substring not found|unterminated|EOF while|command not found|Permission denied",re.I)
st=collections.defaultdict(lambda:collections.Counter())
ex=collections.defaultdict(list)
for id,m,a,s,src in db.execute("select id,model,arm,status,source from runs where exp not like '%direct' and source!='automationbench'"):
  nf=0;nw=0
  for t,tool,cmd,args,res,err,cost in db.execute("select c.turn,tool,cmd,args_json,result,is_error,0 from calls c where run=?",(id,)):
    txt=(cmd or '')+(args or '')
    if tool in('edit','write') or WRITE.search(txt):
      nw+=1
      if (err or FAIL.search((res or '')[:3000])): nf+=1; ex[(m,a)].append((id,t,(res or '')[:160].replace('\n',' ')))
  k=(m,a,src); st[k]['runs']+=1; st[k]['edit_calls']+=nw; st[k]['edit_fail']+=nf; st[k]['runs_w_fail']+=nf>0
  st[k]['unsolved_w_fail']+= (nf>0 and s!='solved'); st[k]['unsolved']+=s!='solved'
for k in sorted(st): print(k,dict(st[k]))
for k in ex: print(k,ex[k][:4])
