# Per-run savings of each proposal, joint; bootstrap over tasks for 10/90 percentiles. Shellmode AB runs E1+E2.
import sys,random,io,contextlib; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
with contextlib.redirect_stdout(io.StringIO()):
    from joint import *
SECTION_TOK=120   # grammar lines moved to the mcp_servers section (estimate: ~590 chars minus the sentence already there)
REDECL_TOK=520
def extra(r):
    p=PR[r['model']]; T=turns(r['id']); C=calls(r['id']); n=len(T)
    d={}
    d['D3']=(REDECL_TOK-15)*(p['w']+p['r']*max(0,n-2))/1e6 - SECTION_TOK*p['r']*n/1e6
    d['D3_nocrossrun']=d['D3']-SECTION_TOK*p['w']/1e6
    c0=[x for x in C if x['turn']==0]
    lo=c0 and all(re.fullmatch(r'\s*shellmode zapier --list\s*',x['cmd'] or '') for x in c0)
    if lo and n>2:
        th=T[0]['thinking_chars']/3.5
        d['D4']=max(0,T[0]['output']-th)*(p['o']+p['w']+p['r']*(n-2))/1e6+T[1]['cache_read']*p['r']/1e6
    elif any('--list' in (x['cmd'] or '') for x in c0):
        d['D4']=20*(p['o']+p['w']+p['r']*(n-2))/1e6
    else: d['D4']=0
    return d
random.seed(7)
for model in ['opus','sonnet']:
    R,tot,s,per=run_model(model)
    rows=[]
    for rid,(r,rs) in per.items():
        e=extra(r); rows.append((r['task'],r['cost'],{**rs,**e}))
    keys=['W','Rp','E','Sd','L','D3','D3_nocrossrun','D4']
    def pct(rs):
        t=sum(c for _,c,_ in rs); return {k:100*sum(d.get(k,0) for _,_,d in rs)/t for k in keys}
    full=pct(rows)
    tasks=sorted(set(t for t,_,_ in rows)); bt=collections.defaultdict(list)
    for _ in range(2000):
        pick=[random.choice(tasks) for _ in tasks]; rs=[x for tk in pick for x in rows if x[0]==tk]
        for k,v in pct(rs).items(): bt[k].append(v)
    print('==',model,'runs',len(rows),'$/run %.4f'%(sum(c for _,c,_ in rows)/len(rows)))
    for k in keys:
        b=sorted(bt[k]); print('  %-14s %.2f%%  (task-bootstrap 10-90: %.2f-%.2f)'%(k,full[k],b[200],b[1800]))
    j=['W','Rp','E','Sd','L','D3']
    jb=sorted(sum(bt[k][i] for k in j) for i in range(2000))
    print('  joint deterministic (W+Rp+E+Sd+L+D3) %.2f%% (%.2f-%.2f); +D4 %.2f%%'%(sum(full[k] for k in j),jb[200],jb[1800],sum(full[k] for k in j)+full['D4']))
