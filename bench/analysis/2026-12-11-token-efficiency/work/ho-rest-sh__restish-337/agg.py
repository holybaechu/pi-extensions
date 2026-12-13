import json,collections
rows=json.load(open('rows.json'))
ov={(66,4):'edit',(66,8):'deadend',(66,9):'deadend',(66,12):'deadend',(66,13):'deadend',(66,14):'verify',
    (137,11):'verify',(208,3):'edit',(208,10):'verify',(208,7):'test',(64,7):'verify',(209,7):'verify',(136,10):'verify',(136,9):'test'}
for r in rows:
    L=ov.get((r['run'],r['turn']),r['label'])
    if L=='edit+test': L='test'
    r['L']=L
cats=['prefix','explore','edit','test','verify','deadend','final']
terms=['o_args','o_think','o_text','w_next','r_next']
A=collections.defaultdict(lambda: collections.defaultdict(float))
runs=collections.defaultdict(set)
for r in rows:
    k=(r['model'],r['arm']); runs[k].add(r['run'])
    A[k][('prefix','w')]+=r['prefix']
    for t in terms: A[k][(r['L'],t)]+=r[t]
    A[k][(r['L'],'n')]+=1
def mean(k,c,t=None):
    n=len(runs[k])
    if t: return A[k][(c,t)]/n
    if c=='prefix': return A[k][('prefix','w')]/n
    return sum(A[k][(c,tt)] for tt in terms)/n
for model in ('opus','sonnet'):
    print('==',model)
    print('arm      '+' '.join(f'{c:>8}' for c in cats)+'   total | args think text write read | turns/cat')
    for arm in ('candidate','default','codemode'):
        k=(model,arm)
        tot=sum(mean(k,c) for c in cats)
        ts=[sum(A[k][(c,t)] for c in cats)/len(runs[k]) for t in terms]
        print(f'{arm:9}'+' '.join(f'{mean(k,c):8.4f}' for c in cats)+f'  {tot:.4f} | '+' '.join(f'{x:.4f}' for x in ts)+' | '+' '.join(f"{c[:3]}{A[k][(c,'n')]/3:.1f}" for c in cats[1:]))
    for base in ('default','codemode'):
        a=(model,'candidate');b=(model,base)
        print(f' gap vs {base}: '+' '.join(f'{c}:{mean(a,c)-mean(b,c):+.4f}' for c in cats))
        print('   by term: '+' '.join(f'{t}:{(sum(A[a][(c,t)] for c in cats)-sum(A[b][(c,t)] for c in cats))/3:+.4f}' for t in terms)+f" prefix:{mean(a,'prefix')-mean(b,'prefix'):+.4f}")
print()
import statistics as st
per=collections.defaultdict(lambda: collections.defaultdict(float))
for r in rows:
    per[r['run']][r['L']]+=sum(r[t] for t in terms)
    per[r['run']]['prefix']+=r['prefix']
    per[r['run']]['args']+=r['o_args']
for rid in sorted(per, key=lambda x:(x)):
    rr=[r for r in rows if r['run']==rid][0]
    print(rid,rr['model'],rr['arm'][:4],' '.join(f"{c[:4]}{per[rid][c]:.4f}" for c in cats+['args']))
import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
print()
for model in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    q=db.execute("select cost,turns,t_output,t_write,result_chars,status,t_read,thinking_chars,n_calls from runs where task like 'rest-sh%' and model=? and arm=?",(model,arm)).fetchall()
    med=lambda i: st.median([x[i] for x in q])
    print(model,arm,f"cost {med(0):.4f} turns {med(1)} out {med(2)} write {med(3)} read {med(6)} res {med(4)} think {med(7)} calls {med(8)} solved {sum(x[5]=='solved' for x in q)}/3 mean {st.mean([x[0] for x in q]):.4f}")
