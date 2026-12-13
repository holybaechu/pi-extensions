# per-turn cache continuity: read[t] vs prompt[t-1]; misses, rewrites, cost
import sqlite3, sys, collections
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':dict(o=20,w=5,r=.2,i=4),'sonnet':dict(o=10,w=2.5,r=.1,i=2)}
runs=db.execute("select id,exp,model,arm,source,cost,turns,c_warm,n_warm from runs").fetchall()
agg=collections.defaultdict(lambda: collections.Counter())
examples=[]
for rid,exp,model,arm,src,cost,nt,cw,nw in runs:
    T=db.execute("select idx,input,output,cache_read,cache_write,ts from turns where run=? order by idx",(rid,)).fetchall()
    key=(model,'E2' if 'direct' in exp else 'E1',src,arm)
    a=agg[key]; a['runs']+=1; a['cost']+=cost
    prev=None
    for idx,inp,out,cr,cwr,ts in T:
        prompt=inp+cr+cwr
        if idx==0:
            a['t0_prompt']+=prompt; a['t0_read']+=cr; a['t0_write']+=cwr; a['t0_input']+=inp
        else:
            gap=prev-cr  # tokens of previous prompt not read back
            if gap>50:
                a['miss_turns']+=1; a['miss_tok']+=gap
                a['miss_$']+=gap*(P[model]['w']-P[model]['r'])/1e6
                if len(examples)<400: examples.append((key,rid,idx,prev,cr,cwr,inp))
            elif gap< -50:
                a['overread_turns']+=1
            a['turns_n']+=1
            a['grow']+= prompt-prev
        prev=prompt
for k in sorted(agg):
    a=agg[k]; n=a['runs']
    print(k, n, 'cost/run %.4f'%(a['cost']/n), 't0 prompt %.0f read %.0f write %.0f inp %.1f'%(a['t0_prompt']/n,a['t0_read']/n,a['t0_write']/n,a['t0_input']/n),
          'miss turns %d (of %d) tok/run %.0f $/run %.5f'%(a['miss_turns'],a['turns_n'],a['miss_tok']/n,a['miss_$']/n), 'over',a['overread_turns'])
import json
json.dump(examples,open('D:/Projects/epsilon/.audit/edge3/work/fixed/miss_examples.json','w'))
