import sqlite3, re, json, sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def strip_heredoc(c):
    # remove heredoc bodies
    out=[];lines=c.split('\n');i=0
    while i<len(lines):
        l=lines[i]; out.append(l)
        m=re.search(r"<<-?\s*['\"]?(\w+)['\"]?",l)
        if m:
            tag=m.group(1); i+=1
            while i<len(lines) and lines[i].strip()!=tag: i+=1
        i+=1
    return '\n'.join(out)
TEST=re.compile(r"\b(pytest|go test|cargo test|npm (run )?test|npx (vitest|jest)|vitest|jest|mvn\b[^|]*\b(test|verify|install)|gradle\w*\s[^|]*test|unittest|tox|yarn test|pnpm (run )?test|make test|dotnet test|tsc\b|cargo (check|build)|go (build|vet)|mvn[^|]*compile|npm run (build|lint|typecheck)|python3? -m pytest|node --test)")
WRITE=re.compile(r"(cat\s*>|>\s*[\w./-]+\s*<<|tee\s|python3?\s*-?\s*<<|\.write_text|open\([^)]*['\"]w|sed -i|perl -pi|apply_patch|git apply|patch\s|cp\s|mv\s|>\s*[\w./~-]+\.\w+)")
DIFF=re.compile(r"\bgit (diff|status|show|log)\b")
READ=re.compile(r"\b(cat|head|tail|sed -n|grep|rg|find|ls|wc|less|nl|jq|python3? -c|pdftotext|unzip -l|file)\b")
def classify(cmds):
    w=t=d=r=False
    for c in cmds:
        s=strip_heredoc(c)
        if TEST.search(s): t=True
        if WRITE.search(c.split('\n')[0]) or re.search(r"<<",c) and WRITE.search(s): w=True
        if DIFF.search(s): d=True
        if READ.search(s): r=True
    if w and t: return 'write+test'
    if t: return 'test'
    if w: return 'write'
    if d: return 'diff/status'
    if r: return 'read'
    return 'other'
rows=[]
for rid,m,src,exp,status in db.execute("select id,model,source,exp,status from runs where arm='candidate' and exp not like '%direct'"):
    ts=db.execute("select idx,n_calls,text_chars,stop from turns where run=? order by idx",(rid,)).fetchall()
    if ts[-1][1]!=0: continue
    lt=[t for t in ts if t[1]>0][-1]
    calls=db.execute("select cmd,args_json,exit_code,is_error,result_chars,tool from calls where run=? and turn=? order by idx",(rid,lt[0])).fetchall()
    cmds=[(c[0] or c[1] or '') for c in calls]
    rows.append(dict(id=rid,m=m,src=src[:3],status=status,turn=lt[0],ncalls=len(calls),text_before=lt[2],cls=classify(cmds),exit=[c[2] for c in calls],err=[c[3] for c in calls],rchars=sum(c[4] or 0 for c in calls),tool=[c[5] for c in calls],cmd0=cmds[0][:160].replace('\n',' | ')))
json.dump(rows,open('D:/Projects/epsilon/.audit/edge3/work/a-finish/last.json','w'))
from collections import Counter
for m in ['opus','sonnet']:
    for s in ['swe','she','aut']:
        R=[r for r in rows if r['m']==m and r['src']==s]
        print(m,s,len(R),dict(Counter(r['cls'] for r in R)),'textBefore',sum(1 for r in R if r['text_before']>0),'multiCall',sum(1 for r in R if r['ncalls']>1),'nonzeroExit',sum(1 for r in R if any(e not in (0,None) for e in r['exit']) or any(r['err'])))
if len(sys.argv)>1:
    for r in rows:
        if r['src']==sys.argv[1]: print(r['id'],r['m'],r['cls'],r['exit'],r['text_before'],r['cmd0'])
