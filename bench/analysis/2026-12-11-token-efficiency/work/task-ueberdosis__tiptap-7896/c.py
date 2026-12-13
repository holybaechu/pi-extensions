import sqlite3,re,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
for rid,model,arm in db.execute("select id,model,arm from runs where task like 'ueberdosis__tiptap-7%' and exp not like '%direct' order by model,arm,id"):
    old=tot=0
    for cmd,args in db.execute("select cmd,args_json from calls where run=? and cat='edit'",(rid,)):
        s=args or ''
        tot+=len(s)
        if arm=='candidate' or 'python3' in (cmd or ''):
            # python replace first arg
            for m in re.finditer(r'replace\((?:"""(.*?)"""|"((?:[^"\]|\.)*)"|\'((?:[^\'\]|\.)*)\')\s*,',cmd or '',re.S):
                old+=len(next(g for g in m.groups() if g is not None))
            for m in re.finditer(r'old_\w+\s*=\s*"""(.*?)"""',cmd or '',re.S): old+=len(m.group(1))
            for m in re.finditer(r'old_\w+\s*=\s*"((?:[^"\]|\.)*)"',cmd or '',re.S): old+=len(m.group(1))
        else:
            try:
                j=json.loads(s)
            except Exception: j=None
            txt=s
            for m in re.finditer(r'oldText"?\s*:\s*(`(.*?)`|"((?:[^"\]|\.)*)")',txt,re.S):
                old+=len(m.group(1))
    print(rid,model,arm,'edit arg chars',tot,'old-text chars',old)
print(db.execute("select section,length(text) from system where run=5").fetchall())
