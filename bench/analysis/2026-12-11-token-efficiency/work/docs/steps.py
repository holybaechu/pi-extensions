import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
def step(tool,cmd):
    s=cmd
    if tool=='write': return 'write'
    if tool=='read': return 'read'
    if re.search(r'/tmp/pi-(bash|codemode)-',s): return 'caplog'
    wr=re.search(r'(>\s*"?/app/output|>\s*"?output/|tools\.write|cat\s*>+\s*"?[\w./-]+\.(txt|md|json|csv)|open\([^)]*(output|out)[^)]*[\'"]w|tee\s+/app/output|cp\s.*/app/output|\.save\(|write_text|>\s*[\w./-]*(note|report|summary|handoff|plan|decision)[\w.-]*\.(txt|md|json|csv))',s)
    if wr: return 'write'
    if re.search(r'/app/output|\boutput/',s) and not re.search(r'/app/data|for f in',s): return 'verify'
    if re.search(r'pdftotext|strings |unzip|openpyxl|docx|zipfile|pypdf|PyPDF|fitz|email\.|xlsx_dump|pdf_text|Tj',s): return 'doc'
    if re.search(r'\b(cat|sed -n|head|tail|less|awk)\b|for f in|while (IFS=)?read',s): return 'read'
    if re.search(r'\bgrep\b|\brg\b',s): return 'grep'
    if re.search(r'\b(find|ls|tree|wc|file|du)\b',s): return 'list'
    if re.search(r'python3?|node|jq',s): return 'compute'
    return 'other'
out=collections.defaultdict(collections.Counter)
nr=collections.Counter(); turns=collections.Counter()
examples=collections.defaultdict(list)
for r in R.values(): nr[(r[1],r[2])]+=1; turns[(r[1],r[2])]+=r[6]
for run,turn,tool,cmd in c.execute("select c.run,c.turn,c.tool,c.cmd from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct'"):
    i,m,arm,*_=R[run]
    k=step(tool,cmd or '')
    out[(m,arm)][k]+=1
    if len(examples[k])<400: examples[k].append((arm,(cmd or '')[:200].replace('\n','⏎')))
# turns with zero calls
for key in sorted(out):
    n=nr[key]
    print(key,'turns/run %.2f calls/run %.2f'%(turns[key]/n,sum(out[key].values())/n),' '.join('%s=%.2f'%(k,v/n) for k,v in sorted(out[key].items())))
import random; random.seed(3)
if len(sys.argv)>1:
  for k,v in examples.items():
    print('####',k)
    for e in random.sample(v,min(8,len(v))): print('  ',e)
