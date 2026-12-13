import sys;sys.path.insert(0,'.')
from callcost import *
import statistics as st
# Opus: within task (any arm), cost and after-first-fix cost for runs with vs without new test files
def info(r):
    cc,seg,pre=callcosts(r); tot=sum(seg)+pre
    kinds=[tk(k) for k in turn_kinds(r)]
    e=[i for i,k in enumerate(kinds) if k=='edit_src']; f=e[0] if e else 10**9
    after=sum(x for i,c,x in cc if i>f)
    wt=any(vcat(c,'swe-rebench')=='test_write' for i,c,x in cc) or any(c['tool']=='codemode' and re.search(r"tools\.write\(\{\s*path:\s*['\"`][^'\"`]*(test|spec)",c['cmd'] or '',re.I) for i,c,x in cc)
    return tot,after,wt
for m in ['opus']:
    diffs=[];dtot=[]
    for task in sorted({runs[r]['task'] for r in runs if runs[r]['source']=='swe-rebench'}):
        I=[(r,)+info(r) for r in runs if runs[r]['task']==task and runs[r]['model']==m]
        a=[x for x in I if x[3]]; b=[x for x in I if not x[3]]
        if a and b:
            d=st.mean(x[2] for x in a)-st.mean(x[2] for x in b); dt=st.mean(x[1] for x in a)-st.mean(x[1] for x in b)
            diffs.append(d); dtot.append(dt)
            print(task[:20],'test n=%d after$ %.3f tot$ %.3f | notest n=%d after$ %.3f tot$ %.3f %s'%(len(a),st.mean(x[2] for x in a),st.mean(x[1] for x in a),len(b),st.mean(x[2] for x in b),st.mean(x[1] for x in b),[(x[0],runs[x[0]]['arm'][:2],runs[x[0]]['status'][:3]) for x in b]))
    print('mean after-diff $%.3f  total-diff $%.3f over %d tasks'%(st.mean(diffs),st.mean(dtot),len(diffs)))
