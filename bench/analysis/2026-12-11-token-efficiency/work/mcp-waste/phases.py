# Arm-neutral phase labels per call: disc (tool discovery), help, read, write, guess, local; cost by phase and arm
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from catcost import *
CMTOOL=re.compile(r'tools\.(?:mcp__zapier__)?(\w+)\s*\(|mcp__zapier__(\w+)')
def plabel(x,arm):
    cmd=x['cmd'] or ''; tool=x['tool']
    if arm=='candidate':
        l=label(x)
        if l.startswith('list'): return 'disc'
        if l.startswith('help'): return 'help' if l=='help' else 'help+'+l.split('+')[1]
        return l
    if tool.startswith('mcp__zapier__'):
        t=tool[len('mcp__zapier__'):]
        if WRITE.search(t): return 'write'
        return 'read'
    if tool=='codemode':
        disc=bool(re.search(r'searchTools|describeTool|describeNamespace|ALL_TOOLS',cmd))
        ts=[a or b for a,b in CMTOOL.findall(cmd)]
        ts=[t for t in ts if t not in('read','bash','edit','write')] 
        kinds=set('write' if WRITE.search(t) else 'read' for t in ts)
        el=len(re.findall(r'not found',x['result'] or ''))
        if disc and not ts: return 'disc'
        if disc: return 'disc+'+('write' if 'write' in kinds else 'read')
        if el>=3 and 'write' not in kinds: return 'guess-loop'
        if not ts: return 'local'
        if kinds=={'write'}: return 'write'
        if 'write' in kinds: return 'read+write'
        return 'read'
    return 'local'
if __name__=='__main__':
    R=runs(c)
    for model in ['opus','sonnet']:
        print('=======',model)
        for arm,e2 in [('candidate',None),('default',0),('codemode',0),('direct',1)]:
            rs=[r for r in R if r['model']==model and r['arm']==arm and (e2 is None or r['exp'].endswith('direct')==bool(e2))]
            tot=sum(r['cost'] for r in rs); n=len(rs)
            agg=collections.defaultdict(lambda:[0,0.0,0.0,0])
            fin=0;pref=0
            for r in rs:
                T,C=percall(r); p=PR[model]
                for x in C:
                    k=plabel(x,arm); a=agg[k]; a[0]+=1; a[1]+=x['ocost']; a[2]+=x['rcost']; a[3]+=x['result_chars']
                last=T[-1]; fin+=last['output']*p['o']/1e6
                pref+=(T[0]['cache_write']+T[0]['cache_read']+T[0]['input'])
            print('--',arm,'runs',n,'$/run %.4f'%(tot/n),'final-turn out %.1f%%'%(100*fin/tot),'prefix tok/run %d'%(pref/n))
            for k,a in sorted(agg.items(),key=lambda kv:-(kv[1][1]+kv[1][2])):
                if a[1]+a[2]<0.002*tot: continue
                print('   %-16s n/run %4.2f  out$ %5.1f%%  res$ %5.1f%%  chars/call %6.0f'%(k,a[0]/n,100*a[1]/tot,100*a[2]/tot,a[3]/a[0]))
