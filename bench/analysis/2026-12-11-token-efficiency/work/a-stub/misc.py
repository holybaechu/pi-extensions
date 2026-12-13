import sqlite3,re,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
# imitation: elision markers in model-written args vs markers seen in results
pat=re.compile(r'(\.\.\. ?\(?\d+ (more )?(lines|chars)|lines? (omitted|truncated|elided)|\[(output )?truncated|rest (of (the )?(file|code) )?unchanged|existing code|\bomitted\b|\[\.\.\.\])',re.I)
cnt=collections.Counter(); ex=[]
for arm,model,args,res in c.execute("select r.arm,r.model,k.args_json,k.result from calls k join runs r on r.id=k.run"):
    cnt[(arm,'calls')]+=1
    if args and pat.search(args): cnt[(arm,'args_marker')]+=1; ex.append((arm,model,pat.search(args).group(0),args[max(0,pat.search(args).start()-80):pat.search(args).end()+40]))
    if res and pat.search(res): cnt[(arm,'res_marker')]+=1
print(cnt)
for e in ex[:12]: print(e)
# git diff before final in SWE
for model in ('opus','sonnet'):
    n=0;gd=0
    for rid,T in c.execute("select r.id,(select max(idx) from turns where run=r.id) from runs r where arm='candidate' and source='swe-rebench' and model=?",(model,)):
        n+=1
        cm=' '.join(x[0] or '' for x in c.execute("select cmd from calls where run=? and turn>=?",(rid,T-2)))
        if re.search(r'git (--no-pager )?diff(?! --stat)',cm): gd+=1
    print(model,'swe runs',n,'git diff in last 2 tool turns',gd)
