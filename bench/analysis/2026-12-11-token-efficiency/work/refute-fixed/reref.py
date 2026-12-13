import sqlite3,re,collections,os
exec(open('args.py').read().split('agg=')[0])
out=collections.Counter()
for run,turn,idx,cmd,ac in c.execute("select run,turn,idx,cmd,arg_chars from calls where arg_chars>=1500"):
    if run not in runs: continue
    m,s,cost,N=runs[run]; k=kind(cmd or '')
    if k not in ('heredoc','pywrite'): continue
    mm=re.search(r"cat\s*>\s*['\"]?([^\s'\"<]+)",cmd) or re.search(r"<<['\"]?\w+['\"]?\s*>\s*['\"]?([^\s'\"]+)",cmd) or re.search(r"p\s*=\s*(?:Path\()?['\"]([^'\"]+)",cmd) or re.search(r"open\(['\"]([^'\"]+)",cmd)
    key=(m,s,k); out[key+('n',)]+=1
    out[key+('lastturn',)]+= turn>=N-2
    if not mm: out[key+('nopath',)]+=1; continue
    b=os.path.basename(mm.group(1))
    later=c.execute("select cmd from calls where run=? and turn>?",(run,turn)).fetchall()
    ref=[x for (x,) in later if x and b in x]
    rd=[x for x in ref if re.search(r"\b(cat|sed -n|head|tail|nl|less|grep|git diff|view)\b",x.split(b)[0][-60:] if b in x else '')]
    out[key+('ref',)]+=bool(ref); out[key+('readlike',)]+=bool(rd)
for k in sorted(out): print(k,out[k])
