"""Chars of raw binary / PDF-object / base64 garbage in results."""
import sys,collections,re;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *
c=db(); NT=nturns(c)
nr=collections.Counter();tot=collections.defaultdict(float)
for run,model,arm,source,*_,cost,turns in runs(c): tot[(model,arm,source)]+=cost;nr[(model,arm,source)]+=1
PDF=re.compile(r'^(?:\d+ \d+ obj|endobj|stream|endstream|xref|trailer|startxref|%%EOF|%PDF-|/[A-Z][A-Za-z]+(?:\s|$)|<<|>>|[\d. ]+ (?:rg|re|cm|Tf|TL|Td|Tj|w|m|l|f\*?|S|n|W|q|Q|BT|ET)\b|[qQnWfS]$|BT|ET|\d{10} \d{5} [nf])')
B64=re.compile(r'^[A-Za-z0-9+/=]{60,}$')
agg=collections.defaultdict(lambda:[0,0.0,0])
for run,model,arm,source,turn,res in c.execute("select r.id,r.model,r.arm,r.source,c.turn,c.result from calls c join runs r on r.id=c.run where r.exp not like '%direct'"):
    if not res: continue
    bad=0
    for l in res.split('\n'):
        s=l.strip()
        nonprint=sum(1 for ch in s if (ord(ch)<32 and ch not in '\t') or ch=='\ufffd')
        if s and (PDF.match(s) or B64.match(s) or nonprint>=max(2,len(s)//10)): bad+=len(l)+1
    if bad>200:
        w,r=tokcost(model,bad,turn,NT[run]); a=agg[(model,arm,source)]; a[0]+=bad; a[1]+=w+r; a[2]+=1
for g,a in sorted(agg.items()):
    n=nr[g]; avg=tot[g]/n
    print(g,f"calls {a[2]}  binary chars/run {a[0]/n:.0f}  {100*a[1]/n/avg:.2f}%")
