import sqlite3,re
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
R=re.compile(r"zipfile|openpyxl|xlrd|from docx|ElementTree|xml\.etree|word/document\.xml|sharedStrings|email\.parser|message_from|PyPDF|pdfminer|fitz|pdftotext|\bstrings\b|unzip -p",re.I)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
for m in ['opus','sonnet']:
  o,w,r=P[m]
  for arm in ['candidate','default']:
    runs=c.execute("select id,cost from runs where model=? and source='shellbench' and arm=? and exp like 'confirm-%-stock-pi'",(m,arm)).fetchall()
    tot=sum(x[1] for x in runs); cost=0; ch=0; nrun=0
    for rid,_ in runs:
        n=c.execute("select count(*) from turns where run=?",(rid,)).fetchone()[0]; hit=0
        for t,aj in c.execute("select turn,args_json from calls where run=?",(rid,)):
            if R.search(aj) and len(aj)>200:
                # count only the parser code part: whole args beyond a 120-char plain command
                k=max(0,len(aj)-120)/2.6
                cost+=k*(o+w+r*(n-1-t))/1e6; ch+=len(aj); hit=1
        nrun+=hit
    print(m,arm,'runs with conversion code %d/%d'%(nrun,len(runs)),'conversion-code args carry %.2f%%'%(100*cost/tot))
