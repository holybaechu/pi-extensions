import sqlite3,json,re,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
RUNS={r[0]:dict(model=r[1],arm=r[2],source=r[3],status=r[4],cost=r[5],task=r[6],exp=r[7]) for r in db.execute("select id,model,arm,source,status,cost,task,exp from runs where source in('swe-rebench','shellbench') and exp not like '%direct'")}
NT={r[0]:r[1] for r in db.execute("select run,count(*) from turns group by run")}
ARM=collections.Counter(); NR=collections.Counter()
for k,r in RUNS.items(): g=(r['model'],r['source'],r['arm']); ARM[g]+=r['cost']; NR[g]+=1
HD=re.compile(r"""(?:cat|tee)\b[^\n|;&]*?(?:>>?\s*|tee\s+(?:-a\s+)?)['"]?([^\s'"<;&|]+)[^\n]*<<-?\s*['"]?(\w+)|<<-?\s*['"]?(\w+)['"]?\s*>>?\s*['"]?([^\s'"<;&|]+)""")
def classify(tool,args,cmd):
    """return set of method labels for file-writing in this call"""
    m=set()
    if tool=='edit': return {'pi-edit'}
    if tool=='write': return {'pi-write'}
    s=cmd or ''
    if tool=='codemode':
        s=args.get('code','') if isinstance(args,dict) else s
        if re.search(r'tools\.edit\s*\(',s): m.add('cm-edit')
        if re.search(r'tools\.write\s*\(',s): m.add('cm-write')
        if re.search(r'writeFile(Sync)?\s*\(',s): m.add('cm-fs')
    # shell-ish detection applies to bash and to codemode strings
    for mm in re.finditer(r"(?:^|[;&|\n]\s*|\bthen\s+|\bdo\s+)(?:cat|tee)\b([^\n]*)",s):
        line=mm.group(1)
        if '<<' in line and (re.search(r">>?\s*['\"]?[\w./~$-]",line) or 'tee' in mm.group(0)):
            tgt=re.search(r">>?\s*['\"]?([^\s'\";&|<]+)",line)
            if tgt and tgt.group(1).startswith('/dev/'): continue
            m.add('heredoc')
    if re.search(r"\bpython3?\b[^\n]*<<|python3?\s+-c",s):
        if re.search(r"open\([^)]*['\"][wa]\+?['\"]|write_text\(|\.write\(|os\.replace|shutil\.(copy|move)",s): 
            m.add('py-write' if not re.search(r"\.replace\(|re\.sub\(",s) else 'py-replace')
    if re.search(r"\bsed\s+(-\w*\s+)*-i|\bsed\s+-i",s) : m.add('sed-i')
    if re.search(r"\bperl\s+-\w*i",s): m.add('perl-i')
    if re.search(r"\b(git\s+apply|patch\s+-p)",s): m.add('patch')
    if re.search(r"(?:echo|printf)\b[^\n|;]*[^2&]>>?\s*['\"]?(?!/dev/)[\w./~-]+\.\w+",s): m.add('echo>')
    return m
