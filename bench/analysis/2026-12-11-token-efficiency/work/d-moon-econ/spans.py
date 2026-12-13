# print the longest verbatim spans (>=K chars) an argument shares with earlier results
import sys,re
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
K=int(sys.argv[3]) if len(sys.argv)>3 else 80
def norm(s): return re.sub(r'[ \t]+',' ',s)
c=con(); rid=int(sys.argv[1]); turn=int(sys.argv[2])
prior=''.join(norm(r[0] or '')+'\n' for r in c.execute("select result from calls where run=? and turn<?",(rid,turn)))
S={hash(prior[i:i+K]) for i in range(len(prior)-K+1)}
cmd=norm(c.execute("select cmd from calls where run=? and turn=?",(rid,turn)).fetchone()[0])
cov=bytearray(len(cmd))
for i in range(len(cmd)-K+1):
    if hash(cmd[i:i+K]) in S:
        for j in range(i,i+K): cov[j]=1
spans=[];i=0
while i<len(cmd):
    if cov[i]:
        j=i
        while j<len(cmd) and cov[j]: j+=1
        spans.append((j-i,cmd[i:j])); i=j
    else: i+=1
print('cmd chars',len(cmd),'covered',sum(cov))
for L,s in sorted(spans,reverse=True)[:5]: print('---',L); print(s[:400])
