exec(open('load.py').read())
c2=sqlite3.connect(DB,uri=True)
prompt={r:t for r,t in c2.execute("select run,text from system where section='user'")}
TOK=re.compile(r"[\w-]+\.[A-Za-z]{1,6}\b|[A-Za-z_][\w]{5,}")
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    for a in ('candidate','default','codemode'):
        R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']==a]
        ll=0; ind=0
        for rid in R:
            T=turns[rid]; ctx=(prompt.get(rid) or '')
            prev_res=''
            for i,t in enumerate(T):
                cl=calls.get((rid,t['idx']),[])
                cmdtxt=' '.join((x['cmd'] or '') for x in cl)
                k=turn_kind(rid,t)
                if i>0 and k=='look' and turn_kind(rid,T[i-1])=='look':
                    ll+=1
                    # strip quoted search patterns? keep identifiers
                    toks=set(TOK.findall(cmdtxt))-{'sed','grep','head','tail'}
                    newin=[x for x in toks if x in prev_res and x not in ctx_before]
                    if toks and not newin and 'pi-bash-' not in cmdtxt: ind+=1
                ctx_before=ctx
                ctx+=cmdtxt
                prev_res=' '.join((x['res'] or '') for x in cl)
                ctx_before=ctx
                ctx+=prev_res
        n=len(R); print(m,s,a[:4],'look>look/run %.2f'%(ll/n),'independent/run %.2f'%(ind/n))
