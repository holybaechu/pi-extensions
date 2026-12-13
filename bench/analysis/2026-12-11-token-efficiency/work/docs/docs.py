import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
ROUTES=[('pdftotext',r'pdftotext'),('pdf_strings',r'strings\b[^|;]*\.pdf|\.pdf[^|;]*\|\s*strings|strings "\$f"|grep -a[o]* .*Tj|Tj\''),('pypdf',r'pypdf|PyPDF|fitz|pdfplumber|pdfminer'),
 ('openpyxl',r'openpyxl'),('pandas',r'pandas|read_excel'),('unzip',r'\bunzip\b'),('zipfile',r'zipfile'),('python-docx',r'import docx|docx\.Document|from docx'),
 ('email-py',r'import email|email\.message_from|email\.policy'),('task-tool',r'tools/\w+\.py|xlsx_dump|pdf_text')]
ERR=[('nomodule',r'No module named|ModuleNotFoundError|ImportError'),('notfound',r'command not found|not found\b'),('pdftotext_usage',r'Usage: pdftotext'),('traceback',r'Traceback \(most recent'),('binary',r'[\x00-\x08\x0e-\x1f]|\ufffd')]
A=collections.defaultdict(collections.Counter)
rows=[]
for run,turn,tool,cmd,res,rc in c.execute("select c.run,c.turn,c.tool,c.cmd,c.result,c.result_chars from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct'"):
    i,m,arm,task,status,cost,nt=R[run]
    cmd=cmd or ''; res=res or ''
    w=char_cost(m,nt,turn)
    hit=[n for n,p in ROUTES if re.search(p,cmd)]
    if not hit: continue
    errs=[n for n,p in ERR if re.search(p,res)]
    key=(m,arm)
    A[key]['calls']+=1; A[key]['res$']+=rc*w
    for h in hit: A[key]['r_'+h]+=1
    for e in errs: A[key]['e_'+e]+=1; A[key]['e$_'+e]+=rc*w
    if errs: rows.append((m,arm,run,turn,errs,cmd[:200].replace('\n','⏎'),[l[:120] for l in res.split('\n') if re.search('|'.join(p for n,p in ERR if n in errs),l)][:2]))
for k in sorted(A): print(k,dict(sorted(A[k].items())))
for r in rows: print(r)
