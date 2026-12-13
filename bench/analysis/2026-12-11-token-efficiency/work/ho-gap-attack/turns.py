import sqlite3,re,json,statistics as st,sys
from collections import defaultdict,Counter
EDIT_SH=re.compile(r"sed -i|perl -0?p?i|python3? - <<|python3? <<|python3? -c|cat >|cat <<|tee |node - <<|node -e|git apply|patch -p|>>? ?[\w./-]+\.(go|java|ts|tsx|js|rs|py|md|json|kt|yaml|yml)\b")
TEST=re.compile(r"mvnw?\b|gradlew?\b|go (test|build|vet)|pytest|cargo (test|build|check|run|nextest)|pnpm|npm (test|run)|npx |vitest|jest|tsc\b|make\b|just ")
VIEW=re.compile(r"\b(sed -n|cat|head|tail|nl|awk|grep|rg|git diff|git show|git status|ls|find|wc)\b")
def classify(arm,tool,cmd,args):
    s=set()
    if arm=='codemode':
        a=args or ''
        if re.search(r"tools\.(edit|write)\(",a): s.add('E')
        if TEST.search(a): s.add('T')
        if re.search(r"tools\.(read|grep|find|ls)\(",a) or VIEW.search(a): s.add('V')
        return s
    if tool in('edit','write'): s.add('E'); return s
    if tool=='read': s.add('V'); return s
    c=cmd or ''
    if EDIT_SH.search(c): s.add('E')
    if TEST.search(c): s.add('T')
    if VIEW.search(c) and not ('E' in s and not re.search(r";|&&",c)): s.add('V')
    return s
def run(db,model,src='swe-rebench'):
    c=sqlite3.connect(f'D:/Projects/epsilon/.audit/edge3/{db}.db')
    runs=c.execute("select id,arm,task from runs where model=? and source=? and exp not like '%direct%'",(model,src)).fetchall()
    agg=defaultdict(Counter)
    for rid,arm,task in runs:
        T=c.execute("select idx,cost,c_output from turns where run=? order by idx",(rid,)).fetchall()
        CL=defaultdict(list)
        for turn,tool,cmd,args,rc,res in c.execute("select turn,tool,cmd,args_json,result_chars,result from calls where run=?",(rid,)):
            CL[turn].append((classify(arm,tool,cmd,args),rc or 0,res or ''))
        a=agg[arm]; a['runs']+=1; a['turns']+=len(T)
        for i,(idx,cost,co) in enumerate(T):
            cl=CL.get(idx)
            if not cl: continue
            K=set().union(*[x[0] for x in cl]); rc=sum(x[1] for x in cl)
            if 'E' in K and 'T' in K: a['fusedET']+=1
            if K=={'E'} or (K<= {'E','V'} and 'E' in K):
                if 'command not found' in ' '.join(x[2] for x in cl): continue
                if rc<2000:
                    a['editonly_short']+=1
                    nx=CL.get(idx+1)
                    if nx:
                        K2=set().union(*[x[0] for x in nx])
                        if 'T' in K2: a['next_T']+=1
                        elif 'E' in K2: a['next_E']+=1
                        elif 'V' in K2: a['next_V']+=1; a['next_V_cost']+=T[i+1][1] if i+1<len(T) else 0
                        else: a['next_other']+=1
                    else: a['next_final']+=1
    for arm,a in agg.items():
        n=a['runs']
        print(db,model,arm,'turns/run %.1f'%(a['turns']/n),'fusedET %.2f'%(a['fusedET']/n),'editonly_short %.2f'%(a['editonly_short']/n),
              'next T/E/V/oth/final',*['%.2f'%(a[k]/n) for k in ['next_T','next_E','next_V','next_other','next_final']],'V-next turn cost/run %.4f'%(a['next_V_cost']/n))
for db in ['heldout','edge3']:
    for m in ['opus','sonnet']: run(db,m)
