import sys;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-mcp')
from base import *
from sig import segs,sig
WKEY={'message':'gmail/slack','event':'cal','row':'row','campaign_member':'sf_cm','opportunity':'sf_opp','task':'sf_task','conversation':'hs'}
IDL=re.compile(r'^\s{0,2}"?(\w*(?:id|Id|key|ts))"?: "?([^"\s]+)"?$')
def kind(s):
    k=sig(s)
    if not k: return None
    if k[0] in WKEY: return WKEY[k[0]]
    if k[0]=='results' and re.search(r'"key": "TST-|key: TST-|\bkey\b.*TST-',s[:600]): return 'jira'
    return None
def ack(s,cmd,k):
    ids=[]
    for l in s.split('\n'):
        m=IDL.match(l)
        if m and m.group(2) not in cmd and m.group(2) not in [v for _,v in ids]: ids.append((m.group(1),m.group(2)))
    if s.startswith('{'):
        for kk,v in re.findall(r'"(id|key|Id|thread_id|ts)": "([^"]+)"',s)[:4]:
            if v not in cmd and (kk,v) not in ids: ids.append((kk,v))
    ids=ids[:3]
    a='ok %s '%k+' '.join('%s=%s'%x for x in ids)+' (+%d fields: --full)'%max(0,s.count('\n')+s.count('": ')-len(ids))
    if k=='jira': a+='\n  differs from sent: summary=New issue created via Zapier'
    return len(a)+1
if __name__=='__main__':
    for m in ['opus','sonnet']:
        b,_,_=tpc(m); R=runs(m); tot=sum(r['cost'] for r in R)
        A=collections.Counter(); N=collections.Counter(); per=collections.Counter()
        for r in R:
            T=turns(r['id']); n=len(T)
            for c in calls(r['id']):
                cmd=c['cmd'] or ''
                if not any(w in cmd for w in WR): continue
                u=unit(m,n,c['turn'])*b
                for s in segs(c['result']):
                    k=kind(s)
                    if not k: continue
                    L=len(s)+1; a=ack(s,cmd,k)
                    jflag='--json' in cmd; raw=s.startswith('{')
                    tag='json-flag' if jflag and raw else ('raw' if raw else 'view')
                    N[tag]+=1; A['gross:'+tag]+=L*u; A['save:'+tag]+=max(0,L-a)*u; A['chars:'+tag]+=L
                    per[r['task']]+=max(0,L-a)*u
        print('==',m,len(R),'runs $%.3f'%tot,dict(N))
        for t in ['view','raw','json-flag']:
            print('  %-9s gross %.2f%%  ack-save %.2f%% chars %d'%(t,100*A['gross:'+t]/tot,100*A['save:'+t]/tot,A['chars:'+t]))
        g=sum(v for k,v in A.items() if k.startswith('gross'));s=sum(v for k,v in A.items() if k.startswith('save'))
        sj=A['save:json-flag']
        print('  all gross %.2f%% save %.2f%%; excluding --json invocations %.2f%%'%(100*g/tot,100*s/tot,100*(s-sj)/tot))
        for t,v in per.most_common(8): print('   ',t,'$%.4f'%v)
