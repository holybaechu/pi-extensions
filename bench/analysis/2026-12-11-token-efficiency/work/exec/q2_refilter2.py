# re-runs of a build/test command: (A) any segment identical (filters, -q stripped) to a segment in an earlier call, no modifying call between;
# (B) the issuing turn's thinking/text says the previous output was hidden/cut. Prints for eyeballing.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/exec')
from classify import *
from collections import defaultdict
runs,nt,calls=load("r.source='swe-rebench' and r.exp not like '%direct'")
TH={(r,i):(th or '')+' '+(tx or '') for r,i,th,tx in c.execute("select run,idx,thinking,text from turns")}
HID=re.compile(r"(truncat|cut off|cut it off|got cut|hid(e|den|ing)|swallow|filter(ed)? out|didn't show|did not show|no output|without the (grep|filter|head|tail)|full output|see (the )?(full|whole|actual|complete)|more of the output|head -?\d* cut|tail cut|grep (missed|hid|didn't))",re.I)
def segs(sh):
    out=set()
    for line in re.split(r"\n|;|&&|\|\|",sh):
        if classify(line):
            s=re.split(r"\s*\|\s*|\s*2>&1|\s*>\s*\S+",line)[0]
            s=re.sub(r"\bcd\s+\S+","",s); s=re.sub(r"\s-q\b|--quiet\b|\btimeout\s+\d+\w?","",s)
            out.add(re.sub(r"\s+"," ",s).strip())
    return out
byrun=defaultdict(list)
for x in calls: byrun[x['run']].append(x)
A=defaultdict(lambda:defaultdict(float)); rows=[]
for run,L in byrun.items():
    m,arm=runs[run][1],runs[run][2]
    for i,x in enumerate(L):
        if x['cls'] not in('test','build'): continue
        sx=segs(x['sh']); same=False; dirty=False; prev=None
        for j in range(i-1,-1,-1):
            y=L[j]
            if y['mod']: dirty=True
            if y['cls'] in('test','build') and sx & segs(y['sh']):
                same=True; prev=y; break
        a_=same and not dirty and not x['mod']
        b_=bool(HID.search(TH.get((run,x['turn']),'')))
        if a_ or b_:
            k='both' if a_ and b_ else ('same_cmd' if a_ else 'text')
            share=1/max(1,sum(1 for z in L if z['turn']==x['turn']))
            usd=turn_cost(run,x['turn'],nt)*share+result_cost(run,x['turn'],x['rc'],m,'swe-rebench',nt)
            rows.append((m,arm,run,x['turn'],k,x['ms']//1000,round(usd,4),re.sub(r'\s+',' ',TH.get((run,x['turn']),''))[:260],'||',x['sh'][-200:].replace('\n',' ')))
for r in rows: print(*r,sep=' | ')
