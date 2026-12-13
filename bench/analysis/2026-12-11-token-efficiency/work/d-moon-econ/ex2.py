import sys, json, re, collections
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
K=40
def norm(s): return re.sub(r'[ \t]+',' ',s)
def sh(s): return {hash(s[i:i+K]) for i in range(max(0,len(s)-K+1))}
c=con()
rows=json.load(open('D:/Projects/epsilon/.audit/edge3/work/d-moon-econ/prov_rows_40.json'))
src=sys.argv[1]; model=sys.argv[2]
sel=[r for r in rows if r[2]==src and r[1]==model and re.search(r'cat\s*>',r[8]) ]
sel.sort(key=lambda r:-r[6])
for rid,m,s,task,turn,n,nres,nown,head in sel[:int(sys.argv[3])]:
    print('#',rid,task[:30],'turn',turn,'chars',n,'cov',nres, head[:90])
