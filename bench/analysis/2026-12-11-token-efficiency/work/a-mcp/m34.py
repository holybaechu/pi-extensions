import sys;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-mcp')
from base import *
import statistics as st
for m in ['opus','sonnet']:
    p=PR[m]; b,_,_=tpc(m); R=runs(m); tot=sum(r['cost'] for r in R)
    red=0; add_hit=0; add_miss=0; m4=0; m4n=0; m4out=[]
    for r in R:
        T=turns(r['id']); C=calls(r['id']); n=len(T)
        rc=collections.Counter()
        for c in C: rc[c['turn']]+=c['result_chars'] or 0
        resid=T[1]['cache_write']+T[1]['input']-T[0]['output']-b*rc[0]-40
        red+=max(0,resid)*(p['w']+p['r']*(n-2))/1e6
        add_hit+=60*p['r']*n/1e6; add_miss+=60*p['w']/1e6
        c0=[c for c in C if c['turn']==0]
        if c0 and all(re.fullmatch(r'\s*shellmode\s+zapier\s+--list\s*',c['cmd'] or '') for c in c0):
            o=T[0]['output']; m4n+=1; m4out.append(o)
            m4+=o*p['o']/1e6 + o*(p['w']+p['r']*(n-2))/1e6 + (T[0]['cache_read']+T[0]['cache_write'])*p['r']/1e6
    print(m,'runs',len(R),'M3 gross %.2f%%  net(cross-run hit) %.2f%%  net(no hit) %.2f%%'%(100*red/tot,100*(red-add_hit)/tot,100*(red-add_hit-add_miss)/tot))
    print('   M4 list-only turn0 runs',m4n,'median out0',st.median(m4out),'saving %.2f%%'%(100*m4/tot))
