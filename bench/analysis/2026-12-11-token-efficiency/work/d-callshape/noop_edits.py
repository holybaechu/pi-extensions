# Unguarded python str.replace edits in all coding runs (all arms' bash/codemode calls): is the old text present in any
# earlier result (the model saw it) or earlier argument (the model wrote it)? A miss is a candidate silent no-op.
import sqlite3,json,re,collections,ast
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs=db.execute("select id,model,source,arm,status from runs where exp not like '%direct' and source in ('swe-rebench','shellbench')").fetchall()
C=collections.Counter(); miss=[]
LIT=re.compile(r"""\.replace\(\s*((?:[rbuf]?'''[\s\S]*?'''|[rbuf]?\"\"\"[\s\S]*?\"\"\"|[rbuf]?'(?:[^'\\n]|\.)*'|[rbuf]?"(?:[^"\\n]|\.)*"))\s*,""")
for rid,model,src,arm,status in runs:
    seen=''; 
    for turn,idx,a,res in db.execute("select turn,idx,args_json,result from calls where run=? order by turn,idx",(rid,)):
        j=json.loads(a); cmd=j.get('command') or j.get('code') or ''
        if 'python' in cmd and '.replace(' in cmd and ('write_text' in cmd or '.write(' in cmd):
            guarded=bool(re.search(r'\bassert\b|\bif\b[^\n]*\bin\b|count\(|raise |sys\.exit|exit\(',cmd))
            for m in LIT.finditer(cmd):
                try: old=ast.literal_eval(m.group(1))
                except Exception: continue
                if not isinstance(old,str) or len(old)<6: continue
                C[(model,arm,'replace')]+=1
                if guarded: C[(model,arm,'guarded')]+=1; continue
                first=old.split('\n')[0].strip() or old.strip()[:40]
                if first and first not in seen:
                    C[(model,arm,'unguarded_unseen')]+=1; miss.append((rid,model,arm,status,turn,first[:70]))
        seen+=cmd+'\n'+(res or '')+'\n'
for k,v in sorted(C.items()): print(k,v)
for m in miss[:30]: print(m)
