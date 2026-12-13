import sqlite3, sys, re, json, collections
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
PR={'opus':dict(o=20e-6,w=5e-6,r=0.2e-6),'sonnet':dict(o=10e-6,w=2.5e-6,r=0.1e-6)}
CPT={'swe-rebench':2.6,'shellbench':2.25}
try: sys.stdout.reconfigure(encoding='utf-8',errors='replace')
except Exception: pass
def db(): return sqlite3.connect(DB,uri=True)
MK=re.compile(r'\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^:]*: ([^\]]+)\]')
def tokcost(model,source,chars,turn,N):
    p=PR[model]; t=chars/CPT[source]; later=max(N-turn-2,0)
    return t*p['w']+t*p['r']*later
FILE=re.compile(r"(?:^|[\s'\"=])((?:/|\./|[\w.-]+/)[\w./@+-]*\.[A-Za-z0-9]{1,6})\b")
def files_in(cmd):
    out=[]
    for m in FILE.finditer(cmd or ''):
        f=m.group(1)
        if f.startswith('/tmp/pi-') or f.endswith('.log') and 'pi-bash' in f: continue
        if f not in out: out.append(f)
    return out
BIN=re.compile(r'[\x00-\x08\x0e-\x1f\ufffd]')
def classify(cmd, res, tool='bash', args=None):
    """class of an output, from command and output text"""
    cmd=cmd or ''; res=res or ''
    if tool=='read': return 'view'
    lc=cmd.lower()
    s=res[:20000]
    nb=len(BIN.findall(s))
    if nb>50 or ('%PDF' in s[:2000] and 'obj' in s) or 'PK\x03\x04' in s[:5000]: return 'binary'
    nreads=len(re.findall(r'(?:^|[;&|(]\s*|\bdo\s+|&&\s*)(?:sed -n|sed |cat |head|tail|nl |awk|pdftotext|unzip -p)', cmd, re.M))
    loop0=re.search(r'\bfor \w+ in\b|\bxargs\b|-exec ', cmd)
    BUILD=r'\b(pytest|mvn|gradle|gradlew|cargo (test|build|check|clippy)|go (test|build|vet)|npm (test|run)|npx |yarn |pnpm |tsc\b|jest|vitest|eslint|ruff|mypy|make\b|tox|unittest|ctest|sbt )'
    ext=re.search(r'pdftotext|docx|openpyxl|xlsx|load_workbook|\.eml\b|email\.|pandas|read_excel|zipfile|unzip -p|strings ', lc)
    if re.search(BUILD, lc) and not (nreads>=2 or loop0): return 'log'
    if ext: return 'extract'
    if nreads>=2 or loop0: return 'multi'
    if re.search(BUILD, lc): return 'log'
    if re.search(r'\bgit (diff|log|show|status)', lc): return 'log'
    lines=res.split('\n'); nl=len(lines)
    # multi-file dumps
    seps=len(re.findall(r'^(==> .* <==|={3,}.*={0,}|-{3,} ?\S+.*|#{3,}.*|\*{3,}.*|FILE: .*|--- ?/.*)$',res,re.M))
    fs=files_in(cmd)
    loop=re.search(r'\bfor \w+ in\b|\bxargs\b|-exec (cat|head|sed)|find .*-exec', cmd)
    if re.search(r'\b(grep|rg|ag|ack)\b', cmd) and not re.search(r'\b(cat|sed -n|head|tail|nl)\b[^|]*\|\s*grep',cmd):
        # search unless also catting
        if not loop and not re.search(r'\bcat\b',cmd): return 'search'
    if loop and re.search(r'\b(cat|head|sed|tail|nl|less|awk)\b', cmd): return 'multi'
    if seps>=2 and re.search(r'\b(cat|head|sed|tail|nl)\b', cmd): return 'multi'
    viewfiles=[f for f in fs]
    if re.search(r'\b(cat|head|sed -n|tail|nl|awk)\b', cmd) and len(viewfiles)>=2: return 'multi'
    if re.search(r'\b(find|ls|tree|du|git ls-files|fd)\b', cmd):
        pathish=sum(1 for l in lines if re.match(r'^\s*[\w./@+-]+/?\s*$',l) or re.match(r'^[d-][rwx-]{9}',l) or re.match(r'^\S*/\S*$',l.strip()))
        if pathish>0.5*nl: return 'listing'
    if re.search(r'\b(cat|head|sed -n|tail|nl|awk|less|bat)\b', cmd) and len(viewfiles)<=1: return 'view'
    if re.search(r'python3? |node |\bjq\b|curl ',cmd): return 'script'
    return 'other'
