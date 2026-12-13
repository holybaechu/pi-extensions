import sqlite3,re,sys,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
CPT=2.4
def cls(cmd):
    c=cmd or ''
    if 'curl' in c or 'raw.githubusercontent' in c or 'repo1.maven' in c: return 'upstream'
    if 'javap' in c or 'unzip' in c: return 'upstream'
    if 'mvn' in c: return 'mvn'
    if re.search(r"python3 - <<|tools\.edit|tools\.write|cat > |cat >> |sed -i",c) or c.startswith('{') and ('oldText' in c or 'edits' in c): return 'edit'
    if c.startswith('git ') or 'git diff' in c or 'git status' in c: return 'git'
    return 'read/search'
runs=db.execute("select id,model,arm,status,cost,turns from runs where task='apache__hugegraph-3037' order by model,arm,rep").fetchall()
agg=collections.defaultdict(lambda: collections.defaultdict(float))
for rid,model,arm,stt,cost,nt in runs:
    po,pw,pr=P[model]
    turns={r[0]:r for r in db.execute("select idx,output,cache_write,cache_read,c_output,thinking_chars,text_chars,call_chars from turns where run=?",(rid,))}
    calls=db.execute("select turn,idx,tool,cmd,args_json,arg_chars,result_chars from calls where run=? order by turn,idx",(rid,)).fetchall()
    d=collections.defaultdict(float)
    for t,(i,out,cw,cr,co,th,tx,cc) in turns.items():
        tot=(th or 0)+(tx or 0)+(cc or 0) or 1
        d['out:thinking']+=co*(th or 0)/tot
        d['out:text']+=co*(tx or 0)/tot
        # call args by class
        cs=[c for c in calls if c[0]==t]
        ac=sum(c[5] or 0 for c in cs) or 1
        for c in cs:
            d['out:args:'+cls(c[3] or c[4])]+=co*(cc or 0)/tot*(c[5] or 0)/ac
    for t,i,tool,cmd,aj,ach,rch in calls:
        later=sum(1 for k in turns if k>t)
        tok=(rch or 0)/CPT
        d['res:'+cls(cmd or aj)]+= tok*pw/1e6 + tok*pr/1e6*max(later-1,0)
    d['TOTAL']=cost
    print(rid,model,arm,stt,round(cost,4), ' '.join(f"{k}={v:.4f}" for k,v in sorted(d.items())))
    for k,v in d.items(): agg[(model,arm)][k]+=v/3
print()
for k,v in agg.items():
    print(k,' '.join(f"{a}={b:.4f}({b/v['TOTAL']*100:.0f}%)" for a,b in sorted(v.items())))
