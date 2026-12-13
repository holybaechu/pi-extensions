# Per-run final-turn decomposition and last-tool-turn classification (candidate arm, plus other arms for comparison)
import sqlite3, re, json, sys
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
PR={'opus':dict(o=20,w=5,r=0.2,i=4),'sonnet':dict(o=10,w=2.5,r=0.1,i=2)}
TEST=re.compile(r'\b(pytest|py\.test|unittest|mvn|mvnw|gradle|gradlew|cargo (test|build|check|clippy)|go (test|vet|build)|npm (run |test)|pnpm|yarn|npx|vitest|jest|tsc|ruff|mypy|ty check|make\b|ctest|tox|eslint|oxlint|checkstyle|javac|node --test|python3? -m (pytest|unittest|py_compile|compileall)|gofmt)')
DIFF=re.compile(r'\bgit (diff|status|stash|log|show)\b')
def strip_heredoc(cmd):
    # remove heredoc bodies so their content does not trigger labels
    out=[];lines=cmd.split('\n');i=0
    while i<len(lines):
        l=lines[i];out.append(l)
        m=re.search(r"<<-?\s*['\"]?(\w+)['\"]?",l)
        if m:
            tag=m.group(1);i+=1
            body=[]
            while i<len(lines) and lines[i].strip()!=tag: body.append(lines[i]);i+=1
            # keep python write markers
            b='\n'.join(body)
            if re.search(r"open\([^)]*['\"]w|\.write\(|write_text|to_csv|to_excel|\.save\(|json\.dump\(",b): out.append('__PYWRITE__')
            if TEST.search(b) and 'subprocess' in b: out.append('__PYTEST__')
        i+=1
    return '\n'.join(out)
def classify(cmd):
    s=strip_heredoc(cmd or '')
    lab=set()
    if re.search(r'\bshellmode\s+\S+\s+\S+',s): lab.add('mcp')
    if '__PYWRITE__' in s or re.search(r'cat\s*>{1,2}\s*\S|cat\s+<<|\btee\b|sed\s+-i|>\s*/app/output|\bcp\b|\bmv\b|patch\b|git apply',s) or re.search(r'[^2&]>{1,2}\s*(?!/dev/null|&)[\w./-]+\.\w+',s): lab.add('write')
    if TEST.search(s) or '__PYTEST__' in s: lab.add('test')
    if DIFF.search(s): lab.add('diff')
    if re.search(r'\b(cat|sed -n|head|tail|grep|rg|ls|find|wc|less|awk|nl|tree|jq|file|stat|pdftotext|unzip -l|strings)\b',s) or re.search(r'python3? -?\s*(-c|-)\b',s): lab.add('read')
    return lab
def primary(lab):
    for k in ('write','test','mcp','diff','read'):
        if k in lab: 
            if k=='write' and 'test' in lab: return 'write+test'
            return k
    return 'other'
def load(arms=('candidate',),exps=None):
    c=sqlite3.connect(DB,uri=True)
    rows=[]
    q="select id,exp,model,arm,task,source,rep,status,cost,turns from runs where arm in (%s)"%','.join('?'*len(arms))
    for rid,exp,model,arm,task,source,rep,status,cost,nturns in c.execute(q,arms).fetchall():
        if exps and exp not in exps: continue
        ts=c.execute("select idx,input,output,cache_read,cache_write,cost,c_output,c_read,c_write,n_calls,stop,thinking,text,thinking_chars,text_chars,call_chars,ts,model_ms from turns where run=? order by idx",(rid,)).fetchall()
        fin=ts[-1]
        d=dict(id=rid,exp=exp,model=model,arm=arm,task=task,source=source,status=status,cost=cost,nturns=len(ts))
        d['fin_ok']= fin[9]==0 and fin[10]=='stop'
        d.update(f_in=fin[1],f_out=fin[2],f_read=fin[3],f_write=fin[4],f_cost=fin[5],f_cout=fin[6],f_cread=fin[7],f_cwrite=fin[8],f_think=fin[13] or 0,f_text=fin[14] or 0,f_textstr=fin[12] or '',f_thinkstr=fin[11] or '')
        tool=[t for t in ts if t[9]>0]
        if not tool: rows.append(d); continue
        lt=tool[-1]
        d.update(l_idx=lt[0],l_out=lt[2],l_text=lt[14] or 0,l_textstr=lt[12] or '',l_ncalls=lt[9])
        calls=c.execute("select cmd,result,exit_code,is_error,result_chars,tool,tool_ms from calls where run=? and turn=? order by idx",(rid,lt[0])).fetchall()
        lab=set()
        for cmd,res,ex,err,rc,tool_,ms in calls: lab|=classify(cmd if tool_=='bash' else (cmd or tool_ or ''))
        d['l_lab']=lab; d['l_prim']=primary(lab)
        d['l_err']=any(x[3] for x in calls); d['l_rchars']=sum(x[4] or 0 for x in calls)
        d['l_cmds']=[x[0] or '' for x in calls]; d['l_res']='\n'.join(x[1] or '' for x in calls)
        d['l_and']=all(('&&' in (x[0] or '')) for x in calls)
        d['l_ms']=sum(x[6] or 0 for x in calls)
        # all-run stats for adoption evidence
        d['tool_turns']=len(tool); d['tool_turns_text']=sum(1 for t in tool if (t[14] or 0)>0)
        allc=c.execute("select cmd,is_error from calls where run=?",(rid,)).fetchall()
        d['n_calls']=len(allc); d['n_and']=sum(1 for x in allc if '&&' in (x[0] or ''))
        d['n_err']=sum(1 for x in allc if x[1])
        # earlier context text for info-use check
        prior=c.execute("select group_concat(result,'\n') from calls where run=? and turn<?",(rid,lt[0])).fetchone()[0] or ''
        prior+= '\n'.join((t[12] or '')+(t[11] or '') for t in ts[:-1])
        prior+= '\n'.join(x[0] or '' for x in c.execute("select cmd from calls where run=?",(rid,)))
        prior+= c.execute("select group_concat(text,'\n') from system where run=?",(rid,)).fetchone()[0] or ''
        d['prior']=prior
        rows.append(d)
    return rows
