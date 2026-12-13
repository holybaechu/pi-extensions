# Find shell pipelines where a shellmode call's output (exact JSON in pipes/vars) is filtered by grep/awk/sed with a pattern written for the compact view.
import sqlite3,re,collections
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
rows=db.execute("select c.run,c.turn,c.cmd,c.result,c.result_chars,r.model,r.task,r.source,r.status from calls c join runs r on r.id=c.run where r.arm='candidate' and c.cmd like '%shellmode %' and r.source='automationbench'").fetchall()
stats=collections.Counter();ex=[]
for rid,t,cmd,res,rc,model,task,src,st in rows:
    # split pipeline segments after a shellmode call
    for m in re.finditer(r'shellmode [^|;\n]*((?:\|[^|;\n]*)+)',cmd):
        pipe=m.group(1)
        g=re.findall(r'grep\s+(?:-[a-zA-Z]+\s+)*(\"[^\"]*\"|\'[^\']*\'|\S+)',pipe)
        if not g: continue
        stats[(model,'shellmode|grep')]+=1
        pats=' '.join(g)
        yaml=bool(re.search(r'\w: |\^ |\^\s|- id:|rows: ',pats))
        if yaml:
            stats[(model,'yaml-pattern')]+=1
            ex.append((rid,t,model,task,pats[:80],cmd[m.start():m.end()][:160].replace('\n',' '),rc))
    for m in re.finditer(r'\$\(shellmode[^)]*\)',cmd):
        stats[(model,'captured-in-var')]+=1
        if re.search(r'grep[^|;]*\w: ',cmd): stats[(model,'var+yaml-grep')]+=1; ex.append((rid,t,model,task,'VAR',cmd[:200].replace('\n',' '),rc))
for k,v in sorted(stats.items()): print(k,v)
for e in ex[:40]: print(e)
