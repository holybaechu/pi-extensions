# Independent: SWE calls whose result is empty ('(no output)'), with a pipe; what the next turn did; cost of next turn.
import sqlite3,re
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
BUILD=re.compile(r"\b(mvnw?|gradlew?|cargo (test|build|check|clippy)|go (test|build|vet)|pytest|npm (test|run)|pnpm|yarn|npx|vitest|jest|tsc|make|tox|python3? -m pytest)\b")
tot={}
for m,a,s,n in c.execute("select model,arm,sum(cost),count(*) from runs where source='swe-rebench' and exp not like '%direct' group by model,arm"): tot[(m,a)]=(s,n)
for m,a in sorted(tot):
    rows=c.execute("""select k.run,k.turn,k.cmd,k.result from calls k join runs r on r.id=k.run where r.model=? and r.arm=? and r.source='swe-rebench' and r.exp not like '%direct' and k.tool='bash'""",(m,a)).fetchall()
    emp=[x for x in rows if x[3].strip() in ('(no output)','') ]
    eb=[x for x in emp if BUILD.search(x[2])]
    ebp=[x for x in eb if re.search(r"(?<!\|)\|(?!\|)",x[2])]
    print(m,a,'runs',tot[(m,a)][1],'bash',len(rows),'empty',len(emp),'empty build',len(eb),'piped',len(ebp))
    for r,t,cmd,res in eb:
        nx=c.execute("select k.cmd,t.cost,t.thinking from calls k join turns t on t.run=k.run and t.idx=k.turn where k.run=? and k.turn=? order by k.idx limit 1",(r,t+1)).fetchone()
        last=[l for l in cmd.strip().split('\n') if l.strip()][-1]
        print('   ',r,t,'| LAST:',last[-140:],'\n       NEXT:',(nx[0][:130].replace('\n',' / ') if nx else 'final turn'),'$',round(nx[1],4) if nx else '','TH:',(nx[2][:120].replace('\n',' ') if nx else ''))
