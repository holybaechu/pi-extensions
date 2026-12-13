# Mechanism measurement, same code on both DBs. Attribution: A(t)=out(t)+write(t+1)+read(t+1).
import sqlite3, re, sys, json, math, statistics as st
PRICE={'opus':dict(o=20,w=5,r=0.2),'sonnet':dict(o=10,w=2.5,r=0.1)}
EDIT=re.compile(r"sed -i|perl -0?pi|python3? - <<|python3? <<|cat >|cat <<|tee |tools\.edit|tools\.write|apply_patch|node - <<|node -e")
TEST=re.compile(r"mvnw?|gradlew?|go (test|build|vet)|pytest|cargo (test|build|check|run)|pnpm|npm (test|run)|npx (vitest|tsc|jest)|tsc ")
VIEW=re.compile(r"\b(sed -n|cat|head|tail|nl|awk|grep)\b")
def load(db):
    c=sqlite3.connect('file:'+db+'?mode=ro',uri=True)
    runs={r[0]:dict(zip(['id','model','arm','task','source','rep','status','cost','warm','turns'],r)) for r in c.execute("select id,model,arm,task,source,rep,status,cost,c_warm,turns from runs where source in ('swe-rebench','shellbench') and arm in ('candidate','default','codemode')")}
    T={};C={}
    for r in c.execute("select run,idx,c_output,c_write,c_read,cache_read,cache_write,n_calls,thinking_chars,text_chars,call_chars,input from turns order by run,idx"):
        if r[0] in runs: T.setdefault(r[0],[]).append(r)
    for r in c.execute("select run,turn,idx,tool,cmd,arg_chars,result,result_chars,tool_ms from calls order by run,turn,idx"):
        if r[0] in runs: C.setdefault(r[0],{}).setdefault(r[1],[]).append(r)
    return runs,T,C
def analyse(db, heldout):
    runs,T,C=load(db); out={}
    for rid,R in runs.items():
        ts=T.get(rid,[]); n=len(ts); P=PRICE[R['model']]
        A=[]
        for i,t in enumerate(ts):
            a=t[2]
            if i+1<n: a+=ts[i+1][3]+ts[i+1][4]
            A.append(a)
        cl=C.get(rid,{})
        m=dict(cost=R['cost']+(R['warm'] if heldout else 0), warm=R['warm'], turns=n, calls=sum(len(v) for v in cl.values()),
               out=sum(t[2] for t in ts), write=sum(t[3] for t in ts[1:]), read=sum(t[4] for t in ts[1:]), prefix=(ts[0][3]+ts[0][4]) if ts else 0,
               argc=sum(t[10] or 0 for t in ts), think=sum(t[8] or 0 for t in ts), resc=sum(x[7] or 0 for v in cl.values() for x in v),
               final=(ts[-1][2] + ((ts[-1][3]+ts[-1][4]) if n else 0)) if n else 0)
        py=cut_g=cut_n=to=miss=0; ncut=nre=nto=npy=0; fused=editonly_then_test=0; ctx=[]
        reread_turns=set()
        for i,t in enumerate(ts):
            calls=cl.get(i,[])
            txt=' '.join((x[6] or '') for x in calls)
            if 'python3: command not found' in txt or 'python3: not found' in txt: py+=A[i]; npy+=1
            if 'Command timed out after' in txt or 'timed out after' in txt and 'seconds' in txt:
                to+=A[i]; nto+=1
            for x in calls:
                cmd=x[4] or ''
                if EDIT.search(cmd) and TEST.search(cmd): fused+=1
                if 'lines omitted. Full output' in (x[6] or '') and R['arm']=='candidate':
                    ncut+=1
                    files={f.split('/')[-1] for f in re.findall(r"[\w./-]+\.\w{1,6}",cmd) if '/' in f or '.' in f}
                    files={f for f in files if len(f)>4 and not f.startswith('pi-bash')}
                    for j in range(i+1,min(i+4,n)):
                        if j in reread_turns: continue
                        for y in cl.get(j,[]):
                            c2=y[4] or ''
                            if VIEW.search(c2) and not EDIT.search(c2) and any(f in c2 for f in files):
                                reread_turns.add(j); nre+=1
                                # net: remove what the re-read content would have cost had it been shown in the first result
                                rest=n-j-1; tok=(y[7] or 0)/2.6
                                net=A[j]-tok*(P['w']+P['r']*rest)/1e6
                                cut_g+=A[j]; cut_n+=max(net,0); break
            # cache miss: read collapses
            if i>0:
                prev=ts[i-1][5]+ts[i-1][6]
                if t[5]<0.5*prev and prev>3000:
                    lost=prev-t[5]; miss+=lost*(P['w']-P['r'])/1e6
            # edit-only turn followed by test-only turn
            if i+1<n and calls and cl.get(i+1):
                c1=' '.join(x[4] or '' for x in calls); c2=' '.join(x[4] or '' for x in cl[i+1])
                if EDIT.search(c1) and not TEST.search(c1) and TEST.search(c2) and not EDIT.search(c2) and sum(x[7] or 0 for x in calls)<2000:
                    editonly_then_test+=1
        cdpre=sum(1 for v in cl.values() for x in v if (x[4] or '').lstrip().startswith('cd ')) if R['arm']=='candidate' else 0
        m.update(py=py,npy=npy,cut_g=cut_g,cut_n=cut_n,ncut=ncut,nre=nre,to=to,nto=nto,miss=miss,fused=fused,e2t=editonly_then_test,cd=cdpre)
        # per-turn base: next request's cache read of prefix context + ~65 frame tokens
        m['turnbase']=(statistics_mean([t[4] for t in ts[1:]]) if n>1 else 0)+65*P['o']/1e6
        out[rid]=(R,m)
    return out
def statistics_mean(x): return sum(x)/len(x) if x else 0
if __name__=='__main__':
    import pickle
    res={'cf':analyse('D:/Projects/epsilon/.audit/edge3/edge3.db',False),'ho':analyse('D:/Projects/epsilon/.audit/edge3/heldout.db',True)}
    pickle.dump(res,open('D:/Projects/epsilon/.audit/edge3/work/ho-gap/mech.pkl','wb'))
    print('ok',{k:len(v) for k,v in res.items()})
