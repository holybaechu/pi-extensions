import sqlite3,re,collections
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
def conn(): return sqlite3.connect(DB,uri=True)
PR={'opus':(5,0.2,20),'sonnet':(2.5,0.1,10)}  # cw, cr, out per Mtok
CPT=2.2
def runs(c,src='shellbench'):
    return c.execute("select id,model,arm,task,status,cost,turns from runs where source=? and exp not like '%direct'",(src,)).fetchall()
def char_cost(model,nturns,turn):
    cw,cr,_=PR[model]
    reads=max(nturns-turn-2,0)
    return (cw+cr*reads)/CPT/1e6
EXT=r'(?:txt|json|eml|html?|csv|log|md|pdf|ics|xlsx|docx|ts|yaml|yml|vcf|svg|xml|rels|npmrc|py|mjs|jsonl|zip|patch|js|tsv|xls|doc|png|jpg|msg|sh|ini|cfg|toml)'
P_PATH=re.compile(r'^\s*(?:[-dlrwx@.+]{10}\s+\d+\s+\S+\s+\S+\s+\d+\s+\S+\s+\S+\s+\S+\s+|\d+\s+(?:\S+\s+\S+\s+)?)?(?:\./|/app/|[\w .\-()&\',#]+/)[^:\n]*$')
P_PATHEXT=re.compile(r'^\s*(?:\d+\s+)?[^:\n]*\.'+EXT+r'\s*$',re.I)
P_LSL=re.compile(r'^[-dl][rwx-]{9}[.@+]?\s+\d+')
P_TOTAL=re.compile(r'^(total \d+|\s*\d+\s+total)$')
P_HDR=re.compile(r'^\s*(={2,}|-{2,}|#{3,}|\*{3,}|>{3,})\s*\S.*$|^\s*(={3,}|-{3,})\s*$')
P_GREP=re.compile(r'^[^:\s][^:]*\.'+EXT+r'(?::\d+)?:',re.I)
P_UNZIPL=re.compile(r'^\s*\d+\s+\d{4}-\d\d-\d\d \d\d:\d\d\s+\S')
def line_class(l):
    s=l.strip()
    if not s: return 'blank'
    if P_HDR.match(l): return 'hdr'
    if P_LSL.match(s) or P_TOTAL.match(s) or P_UNZIPL.match(l): return 'list'
    if P_GREP.match(s): return 'grep'
    if (P_PATHEXT.match(l) or P_PATH.match(l)) and len(s)<220 and ('/' in s or P_PATHEXT.match(l)): return 'list'
    tags=s.count('<')
    if tags>=3 and tags*12>len(s)*0.3: return 'markup'
    if re.search(r'\b(endobj|endstream|xref|/Type\s*/|/Filter|/Length \d)',s) or s.startswith('%PDF'): return 'pdfraw'
    OKP=set(' .,:;-_/()$%@#&*+=?!<>[]{}|~^'+chr(9)+chr(39)+chr(34)+chr(92)+chr(96))
    np=sum(1 for ch in s if not (ch.isalnum() or ch in OKP))
    if np>len(s)*0.2: return 'binary'
    return 'content'
