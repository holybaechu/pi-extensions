# Long strings in Shellmode results: chars beyond a cut limit, and whether the tail is used later (5-word shingle appears in later thinking/text/args)
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from dup import *
BS=chr(92)
R=runs(c,"source='automationbench' and arm='candidate'")
def strings(res):
    # quoted strings and bare long values in lines
    out=[]
    for m in re.finditer(r'"((?:[^"'+BS+BS+r']|'+BS+BS+r'.)*)"',res): out.append(m.group(1))
    for l in res.split('\n'):
        mm=re.match(r'^\s*(?:-\s*)?[\w.|]+:\s+([^"].*)$',l)
        if mm: out.append(mm.group(1))
    return out
for LIM in (300,800):
  for model in ['opus','sonnet']:
    tot=sum(r['cost'] for r in R if r['model']==model)
    cut=0; cutcost=0; used=0; usedcost=0; nlong=0; nused=0; byt=collections.Counter()
    for r in R:
        if r['model']!=model: continue
        T,C=percall(r)
        later_text=collections.defaultdict(str)
        txt=[(t['idx'],(t['thinking'] or '')+' '+(t['text'] or '')) for t in T]
        for x in C:
            if label(x) in ('list','help') or not x['result_chars']: continue
            unit=x['rcost']/x['result_chars']
            lt=' '.join(s for i,s in txt if i>x['turn'])+' '.join((y['cmd'] or '') for y in C if y['turn']>x['turn'])
            ltn=re.sub(r'\s+',' ',lt.replace(BS+'n',' ')).lower()
            for s in strings(x['result']):
                if len(s)<=LIM: continue
                nlong+=1; tail=s[LIM:]; k=len(tail)
                cut+=k; cutcost+=k*unit
                w=re.sub(r'\s+',' ',tail.replace(BS+'n',' ')).lower().split(' ')
                sh=[' '.join(w[i:i+5]) for i in range(0,max(1,len(w)-4),2)]
                if any(len(q)>20 and q in ltn for q in sh): used+=k; usedcost+=k*unit; nused+=1
                byt[(invocations(x['cmd'])[0][0] if invocations(x['cmd']) else label(x))]+=k*unit
    print('LIM',LIM,model,'long strings',nlong,'tail $%.3f = %.1f%%'%(cutcost,100*cutcost/tot),'tail quoted later in',nused,'strings ($%.3f=%.1f%%)'%(usedcost,100*usedcost/tot),'top',[(k,round(100*v/tot,1)) for k,v in byt.most_common(5)])
