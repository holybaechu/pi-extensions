import sqlite3,re,json,statistics as st,collections,sys
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/heldout.db?mode=ro',uri=True)
P={'opus':dict(o=20,w=5,r=.2,i=4),'sonnet':dict(o=10,w=2.5,r=.1,i=2)}
CAL={'opus':(0.38,78),'sonnet':(0.39,70)}
EDIT=re.compile(r"open\([^)]*,\s*'w'\)|\.write\(|sed -i|cat >|tools\.(edit|write)|> ?/tmp/t\.go|git stash")
BUILD=re.compile(r"go (build|vet|test)\b|gofmt")
DEAD=re.compile(r"go env|curl|GOMODCACHE")
VIEWAFTER=re.compile(r"git diff|gofmt -d|sed -n|grep|cat |ls ")
def kind_call(cmd,res,first_edit_seen,ms):
    if 'timed out after' in (res or '')[-200:] or 'Wall time 90' in (res or '')[:200]: return 'deadend'
    if DEAD.search(cmd): return 'deadend'
    if EDIT.search(cmd): return 'edit'
    if BUILD.search(cmd): return 'test'
    if first_edit_seen: return 'verify'
    return 'explore'
PRI=['deadend','edit','test','verify','explore']
def run_rows(rid):
    m,arm=c.execute("select model,arm from runs where id=?",(rid,)).fetchone()
    turns=c.execute("select idx,output,cache_read,cache_write,input,n_calls,thinking_chars,text_chars,call_chars,cost from turns where run=? order by idx",(rid,)).fetchall()
    calls=collections.defaultdict(list)
    for t,cmd,res,ms,rc in c.execute("select turn,cmd,result,tool_ms,result_chars from calls where run=? order by turn,idx",(rid,)):
        calls[t].append((cmd or '',res or '',ms or 0,rc or 0))
    seen=False; kinds={}
    for t,*_ in turns:
        ks=[]
        for cmd,res,ms,rc in calls.get(t,[]):
            k=kind_call(cmd,res,seen,ms); ks.append(k)
            if k=='edit': seen=True
        kinds[t]=min(ks,key=PRI.index) if ks else 'final'
    return m,arm,turns,kinds,calls
def decompose(rid,override=None):
    m,arm,turns,kinds,calls=run_rows(rid)
    if override: kinds.update(override)
    p=P[m]; a,b=CAL[m]
    out=collections.Counter()
    for j,(t,o,cr,cw,inp,n,th,tx,cc,cost) in enumerate(turns):
        k=kinds[t]
        argt=min(o,a*cc+b*n) if n else 0
        txt=min(o-argt,tx/4)
        thk=max(0,o-argt-txt)
        out[(k,'out_args')]+=argt*p['o']/1e6; out[(k,'out_think')]+=thk*p['o']/1e6; out[(k,'out_text')]+=txt*p['o']/1e6
        out[(k,'read')]+=cr*p['r']/1e6+inp*p['i']/1e6
        # cache write at turn t is caused by previous turn's output+results -> attribute to previous kind (turn0 -> 'prefix')
        pk=kinds[turns[j-1][0]] if j>0 else 'prefix'
        out[(pk,'write')]+=cw*p['w']/1e6
    return m,arm,kinds,out
if __name__=='__main__':
    for rid in map(int,sys.argv[1:]):
        m,arm,kinds,out=decompose(rid)
        print(rid,m,arm,' '.join(f"{t}:{k[:3]}" for t,k in kinds.items()))
