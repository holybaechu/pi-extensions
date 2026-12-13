# Provenance of call-argument characters: how much of what the model types already existed verbatim
# in earlier context (tool results, task prompt, its own earlier arguments). Upper bound for
# "tool produces the content" / "pass by reference" mechanisms.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
K=int(sys.argv[1]) if len(sys.argv)>1 else 40
CPT=2.47
c=con()
def shingles(s,k=K):
    return {hash(s[i:i+k]) for i in range(0,max(0,len(s)-k+1))}
def covered(s,S,k=K):
    cov=bytearray(len(s))
    for i in range(0,len(s)-k+1):
        if hash(s[i:i+k]) in S:
            for j in range(i,i+k): cov[j]=1
    return cov
def norm(s): return re.sub(r'[ \t]+',' ',s)
agg=collections.defaultdict(lambda: collections.defaultdict(float))
rows=[]
for rid,model,src,task,st,cost,nt in runs(c):
    p=P[model]
    T=turns(c,rid); C=calls(c,rid); nT=len(T)
    Sres=shingles(norm(user(c,rid))); Sarg=set()
    g=agg[(model,src)]; g['runs']+=1; g['cost']+=cost
    byturn=collections.defaultdict(list)
    for cl in C: byturn[cl[0]].append(cl)
    for ti in range(nT):
        later=nT-ti-1  # turns after this one: first writes it, rest read it
        for (turn,idx,tool,cmd,aj,ac,res,rc) in byturn.get(ti,[]):
            s=norm(cmd or aj or '')
            if not s: continue
            cr=covered(s,Sres); ca=covered(s,Sarg)
            nres=sum(cr); nown=sum(1 for a,b in zip(cr,ca) if b and not a); n=len(s)
            # unit cost of one arg char: output + write-back at next turn + reads on later turns
            unit=(p['out']+(p['w'] if later>=1 else 0)+p['r']*max(0,later-1))/1e6/CPT
            unit_out=p['out']/1e6/CPT
            big = n>=300
            g['arg_cost']+=n*unit; g['res_cov']+=nres*unit; g['own_cov']+=nown*unit
            if big: g['big_arg']+=n*unit; g['big_res']+=nres*unit; g['big_own']+=nown*unit
            rows.append((rid,model,src,task,turn,n,nres,nown,cmd[:80].replace('\n','|')))
        # add this turn's results and args to the pools AFTER the turn
        for (turn,idx,tool,cmd,aj,ac,res,rc) in byturn.get(ti,[]):
            Sres|=shingles(norm(res or '')); Sarg|=shingles(norm(cmd or aj or ''))
for k in sorted(agg):
    g=agg[k]; C=g['cost']
    print(k,'runs %d  args %.1f%%  covered-by-results %.1f%%  by-own-earlier-args %.1f%% | calls>=300ch: args %.1f%% res %.1f%% own %.1f%%'%(g['runs'],100*g['arg_cost']/C,100*g['res_cov']/C,100*g['own_cov']/C,100*g['big_arg']/C,100*g['big_res']/C,100*g['big_own']/C))
import json
json.dump(rows,open('D:/Projects/epsilon/.audit/edge3/work/d-moon-econ/prov_rows_%d.json'%K,'w'))
