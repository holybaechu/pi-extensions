# Size the bash redeclaration and the --list turn on Shellmode AB runs (E1+E2).
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from lib import *
def regress(xs,ys):
    n=len(xs); mx=sum(xs)/n; my=sum(ys)/n
    b=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs); return my-b*mx,b
for model in ['opus','sonnet']:
    p=PR[model]; R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
    xs=[];ys=[];agg=collections.Counter(); n0=0
    for r in R:
        T=turns(r['id']); C=calls(r['id'])
        c0=[x for x in C if x['turn']==0]
        listonly= c0 and all(re.fullmatch(r'\s*shellmode zapier --list\s*',x['cmd'] or '') for x in c0)
        if listonly and len(T)>2:
            n0+=1
            xs.append(sum(x['result_chars'] for x in c0)); ys.append(T[1]['cache_write']+T[1]['input']-T[0]['output'])
            n=len(T)
            # list turn costs: output of turn0 (written+read later), request 0's read and write are kept (they happen anyway), request 1 read of prefix
            agg['out0']+=T[0]['output']*(p['o']+p['w']+p['r']*(n-2))/1e6
            agg['req1read']+=0  # computed below
            agg['listtok']+=0
            agg['turns']+=n
    a,b=regress(xs,ys)
    print('==',model,'runs',len(R),'list-only turn0 runs',n0,'cost $%.3f'%tot)
    print('  cw1-out0 = %.0f tok + %.3f tok/char * listchars  (chars/tok %.2f)'%(a,b,1/b))
    # redecl cost per run with a tokens (includes tool_result framing ~15 tok)
    red=0; lst=0; out0=0; req=0
    for r in R:
        T=turns(r['id']); n=len(T); C=calls(r['id'])
        red+=(a-15)*(p['w']+p['r']*max(0,n-2))/1e6
        c0=[x for x in C if x['turn']==0 and '--list' in (x['cmd'] or '')]
        lc=sum(x['result_chars'] for x in c0)
        lst+=lc*b*(p['w']+p['r']*max(0,n-2))/1e6
        if c0:
            out0+=T[0]['output']*(p['o']+p['w']+p['r']*max(0,n-2))/1e6
            # one fewer request: its cache read of the prefix it would have re-read (prefix = cache_read+cache_write of req1 minus new stuff) approximated by T[1] cache_read
            req+=T[1]['cache_read']*p['r']/1e6
    nR=len(R)
    print('  redeclaration ~%.0f tok: $%.4f/run = %.2f%%'%(a-15,red/nR,100*red/tot))
    print('  --list result at turn0: $%.4f/run = %.2f%%'%(lst/nR,100*lst/tot))
    print('  turn0 output (list call): $%.4f/run = %.2f%%   request-1 prefix read: $%.4f/run = %.2f%%'%(out0/nR,100*out0/tot,req/nR,100*req/tot))
    print('  mean turn0 output tok %.0f, mean turns %.1f'%(sum(turns(r['id'])[0]['output'] for r in R)/nR, sum(r['turns'] for r in R)/nR))
