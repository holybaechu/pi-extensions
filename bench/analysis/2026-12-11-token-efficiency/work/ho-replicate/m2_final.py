# Item 2b: final message length, and what the last tool turn before the final message did (crude classifier, eyeball samples)
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
import statistics as st
TEST=re.compile(r'\b(pytest|go test|go vet|go build|cargo (test|build|check|coverage)|mvnw?\b|gradlew?|npm (run )?test|pnpm|yarn|vitest|jest|tsc\b|make\b|python3? -m (pytest|unittest)|node --test|just )')
WRITE=re.compile(r"<<|open\([^)]*['\"][wa]|write_text|sed -i|\bcp\b|\bmv\b|>\s*[\w/.]")
for w in ('cf','ho'):
    c=db(w)
    for m,s in CELLS:
        rs=[r for r in cand_runs(c,w) if r[1]==m and r[2]==s]
        L=[]; kinds=collections.Counter(); samp=[]
        for r in rs:
            T=c.execute("select idx,text_chars,n_calls from turns where run=? order by idx",(r[0],)).fetchall()
            L.append(T[-1][1])
            prev=[t for t in T[:-1] if t[2]>0]
            if not prev: kinds['none']+=1; continue
            cmds=[x[0] or '' for x in c.execute("select cmd from calls where run=? and turn=?",(r[0],prev[-1][0]))]
            j=' ; '.join(cmds)
            k='test/build' if TEST.search(j) else ('write' if WRITE.search(j) else 'look/other')
            if TEST.search(j) and WRITE.search(j): k='write+test'
            kinds[k]+=1
            if len(samp)<3: samp.append((r[0],k,j[:100].replace('\n',' ')))
        print(w,m,s,'n=%d final text chars min %d median %d; last tool turn: %s'%(len(rs),min(L),st.median(L),dict(kinds)))
        for x in samp: print('     ',x)
