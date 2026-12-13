# Exit-status visibility on coding tasks, bash calls (candidate, default). Also codemode bash() strings roughly.
import sqlite3,re,sys
from collections import defaultdict,Counter
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
runs={r[0]:r for r in c.execute("select id,model,arm,task,source,status,cost from runs where source!='automationbench' and exp not like '%direct'")}
def strip_heredocs(s):
    return re.sub(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\s*\1\s*(?=\n|$)","<<H",s,flags=re.S)
def last_stage(line):
    # last top-level pipe stage of the last non-empty line (ignore ||)
    parts=re.split(r"(?<!\|)\|(?!\|)",line)
    return parts[-1].strip() if len(parts)>1 else None
FILTER=re.compile(r"^(grep|egrep|rg|tail|head|wc|sort|uniq|cut|awk|sed|cat|tee|less|column|tr|xargs)\b")
PLUMB=[('echo$?',re.compile(r"echo[^\n;|&]*\$\?")),('PIPESTATUS',re.compile(r"PIPESTATUS")),
       ('&&echo',re.compile(r"&&\s*echo\s+['\"]?[A-Z_ ]*(OK|PASS|SUCCESS|DONE|done|ok|passed|success|BUILD)",re.I)),
       ('||echo',re.compile(r"\|\|\s*echo\s")),('exitvar',re.compile(r"(EXIT|exit|rc|status)=\$\?")),('pipefail',re.compile(r"pipefail"))]
agg=defaultdict(Counter); costs=defaultdict(float); ex=defaultdict(list)
rows=c.execute("select run,turn,idx,tool,cmd,result,exit_code,is_error,result_chars,tool_ms from calls order by run,turn,idx").fetchall()
for run,turn,idx,tool,cmd,res,ec,iserr,rc,ms in rows:
    if run not in runs or tool!='bash' or not cmd: continue
    _,m,arm,task,src,st,cost=runs[run]
    k=(m,src,arm); a=agg[k]; a['calls']+=1
    s=strip_heredocs(cmd)
    lines=[l for l in s.strip().split('\n') if l.strip()]
    last=lines[-1] if lines else ''
    # last statement of last line
    stmt=re.split(r";|&&",last)[-1]
    ls=last_stage(stmt)
    res=res or ''
    empty = res.strip()=='' or res.strip().startswith('(no output)')
    m_ec=re.search(r"Command exited with code (\d+)\s*$",res)
    code=int(m_ec.group(1)) if m_ec else 0
    if ls is not None:
        a['pipe_last']+=1
        f=FILTER.match(ls)
        if f:
            a['pipe_filter_last']+=1
            if f.group(1) in('grep','egrep','rg') and code==1:
                a['grep_exit1']+=1
                if empty or re.match(r"^\(no output\)",res.strip()): a['grep_exit1_empty']+=1; ex[k].append((run,turn,ms,cmd[:160].replace('\n',' | ')))
    if empty and code==0: a['silent_ok']+=1
    if code!=0: a['nonzero']+=1
    for name,p in PLUMB:
        if p.search(s): a['pl_'+name]+=1
    if any(p.search(s) for _,p in PLUMB): a['plumb_any']+=1
for k in sorted(agg):
    print(k,dict(agg[k]))
print()
for k in sorted(ex):
    print(k,len(ex[k]))
    for e in ex[k][:40]: print('   ',e)
