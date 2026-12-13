import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
PAT={'eml_hdr':re.compile(r'^(Message-ID|Content-Type|Content-Transfer-Encoding|MIME-Version|X-[\w-]+|Return-Path|Received|DKIM|In-Reply-To|References|Thread-\w+):',re.I),
     'ics_boiler':re.compile(r'^(BEGIN:|END:|VERSION:|PRODID:|UID:|DTSTAMP:|CALSCALE:|METHOD:|SEQUENCE:|TRANSP:|STATUS:CONFIRMED)'),
     'qp_soft':re.compile(r'=$'),
     'html_style':re.compile(r'(font-family|border-collapse|padding:|margin:|<style|</style|<meta|<!doctype|<head>|<html)',re.I),
     'json_punct':re.compile(r'^\s*[\]\[{}],?\s*$')}
A=collections.defaultdict(collections.Counter)
ws=collections.Counter()
for run,turn,res in c.execute("select c.run,c.turn,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct'"):
    i,m,arm,task,status,cost,nt=R[run]; w=char_cost(m,nt,turn)
    for l in (res or '').split('\n'):
        for k,p in PAT.items():
            if p.search(l):
                A[(m,arm)][k]+=(len(l)+1)*w
                if k=='qp_soft': A[(m,arm)][k]-= (len(l)+1)*w; A[(m,arm)][k]+=2*w
                break
        # leading indentation whitespace (json pretty print)
        ind=len(l)-len(l.lstrip(' '))
        if ind>=4: A[(m,arm)]['indent']+=(ind-2)*w
cost=collections.Counter()
for r in R.values(): cost[(r[1],r[2])]+=r[5]
for k in sorted(A):
    print(k,' '.join('%s=%.2f%%'%(x,100*v/cost[k]) for x,v in A[k].items()), 'sum=%.2f%%'%(100*sum(A[k].values())/cost[k]))
