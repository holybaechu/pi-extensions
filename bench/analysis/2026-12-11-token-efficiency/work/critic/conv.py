import sqlite3,re
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
R=re.compile(r"zipfile|openpyxl|xlrd|python-docx|from docx|ElementTree|xml\.etree|word/document\.xml|xl/sharedStrings|email\.parser|message_from|PyPDF|pdfminer|fitz|pdftotext|\bstrings\b|unzip -p",re.I)
NF=re.compile(r"command not found|No module named|ModuleNotFoundError",re.I)
for m in ['opus','sonnet']:
  for arm in ['candidate','default','codemode']:
    runs=c.execute("select id,cost from runs where model=? and source='shellbench' and arm=? and exp like 'confirm-%-stock-pi'",(m,arm)).fetchall()
    tot=sum(x[1] for x in runs); conv=0; nf=0; nconv=0; nnf=0
    for rid,_ in runs:
        for idx,cost in c.execute("select idx,cost from turns where run=?",(rid,)):
            cs=c.execute("select args_json,result from calls where run=? and turn=?",(rid,idx)).fetchall()
            if any(R.search(a) for a,_ in cs): conv+=cost; nconv+=1
            if any(NF.search(r or '') for _,r in cs): nf+=cost; nnf+=1
    print(m,arm,'turns w/ conversion code: %.1f%% (%d turns)'%(100*conv/tot,nconv),' turns w/ not-found/module errors: %.1f%% (%d)'%(100*nf/tot,nnf))
