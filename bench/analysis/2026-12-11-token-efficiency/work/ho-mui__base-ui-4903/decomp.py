# Per-step cost attribution with hand labels (read every turn by eye).
import sqlite3, statistics as st, sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
P={'opus':dict(o=20,w=5,r=0.2),'sonnet':dict(o=10,w=2.5,r=0.1)}
# labels: E explore, X re-read after a cap cut, F fix loop (edit/test/debug before fix passes), V verify after fix, D dead end, Z final
def L(n,spec):
    lab=['F']*n
    for k,v in spec.items():
        for i in (k if isinstance(k,tuple) else (k,)): lab[i]=v
    return lab
R=lambda a,b:tuple(range(a,b+1))
labels={
 50:L(32,{R(0,2):'E',3:'X',4:'E',5:'E',6:'E',7:'D',R(8,19):'F',20:'X',21:'V',22:'V',R(23,26):'F',R(27,30):'V',31:'Z'}),
 121:L(25,{0:'E',1:'E',2:'X',3:'E',4:'E',5:'D',R(6,7):'F',R(8,9):'E',10:'X',R(11,19):'F',R(20,23):'V',24:'Z'}),
 195:L(22,{R(0,3):'E',4:'X',5:'E',6:'E',R(7,10):'F',11:'D',12:'F',13:'V',14:'V',15:'V',16:'D',17:'D',18:'V',19:'D',20:'V',21:'Z'}),
 51:L(15,{R(0,3):'E',R(4,9):'F',10:'V',11:'D',12:'V',13:'V',14:'Z'}),
 122:L(12,{R(0,2):'E',R(3,6):'F',R(7,10):'V',11:'Z'}),
 193:L(19,{R(0,2):'E',R(3,11):'F',R(12,17):'V',18:'Z'}),
 49:L(19,{R(0,3):'E',4:'D',R(5,10):'F',R(11,17):'V',18:'Z'}),
 123:L(27,{R(0,3):'E',R(4,13):'F',14:'D',15:'F',16:'F',R(17,25):'V',26:'Z'}),
 194:L(22,{R(0,3):'E',4:'D',R(5,17):'F',R(18,20):'V',21:'Z'}),
 266:L(5,{0:'E',1:'E',2:'D',3:'F',4:'Z'}),
 337:L(11,{0:'E',1:'E',2:'X',3:'X',4:'D',R(5,9):'F',10:'Z'}),
 411:L(20,{0:'E',1:'E',2:'X',3:'X',6:'D',5:'E',R(16,18):'V',19:'Z'}),
 267:L(20,{R(0,2):'E',4:'E',6:'D',8:'D',12:'D',18:'V',19:'Z'}),
 338:L(7,{0:'E',1:'E',5:'V',6:'Z'}),
 409:L(7,{0:'E',1:'E',6:'Z'}),
 265:L(5,{0:'E',1:'E',2:'D',3:'F',4:'Z'}),
 339:L(5,{0:'E',1:'E',2:'D',3:'F',4:'Z'}),
 410:L(12,{R(0,5):'E',6:'D',R(7,10):'F',11:'Z'}),
}
out={}
for rid,lab in labels.items():
    model,arm,cost,warm,status=db.execute('select model,arm,cost,c_warm,status from runs where id=?',(rid,)).fetchone()
    p=P[model]
    T=db.execute('select idx,output,cache_write,cache_read,c_output,c_write,c_read,thinking_chars,text_chars,call_chars,cost from turns where run=? order by idx',(rid,)).fetchall()
    n=len(T); assert n==len(lab),(rid,n,len(lab))
    kinds={}; terms={'args':0,'think':0,'text':0,'write':0,'read':0}
    tot=0
    for i,(idx,o,cw,cr,co,cwd,crd,th,tx,ca,c) in enumerate(T):
        k=lab[i]
        chars=th+tx+ca or 1
        terms['args']+=co*ca/chars; terms['think']+=co*th/chars; terms['text']+=co*tx/chars
        terms['write']+=cwd; terms['read']+=crd
        # step cost: own output + next turn's cache write (own output+results) + later reads of those tokens
        s=co
        if i==0: kinds['prefix']=kinds.get('prefix',0)+cwd+cw*(n-1)*p['r']/1e6
        if i+1<n:
            w=T[i+1][2]; s+=T[i+1][5]+w*(n-2-i)*p['r']/1e6
        kinds[k]=kinds.get(k,0)+s
        tot+=c
    kinds['resid']=tot-sum(kinds.values())
    kinds['warm']=warm
    out[rid]=dict(model=model,arm=arm,cost=cost,status=status,n=n,kinds=kinds,terms=terms)
import json
json.dump(out,open('D:/Projects/epsilon/.audit/edge3/work/ho-mui__base-ui-4903/decomp.json','w'),indent=1)
K=['prefix','E','X','F','V','D','Z','resid','warm']
print('run arm model status cost turns | '+' '.join(K)+' | args think text write read')
for rid,v in sorted(out.items(),key=lambda x:(x[1]['model'],x[1]['arm'])):
    print(rid,v['arm'][:4],v['model'][:3],v['status'][:3],'%.4f'%v['cost'],v['n'],'|',' '.join('%.4f'%v['kinds'].get(k,0) for k in K),'|',' '.join('%.4f'%v['terms'][t] for t in ('args','think','text','write','read')))
print()
for m in ('opus','sonnet'):
    for a in ('candidate','codemode','default'):
        rs=[v for v in out.values() if v['model']==m and v['arm']==a]
        mean=lambda f:sum(f(v) for v in rs)/len(rs)
        print(m,a,'mean cost %.4f'%mean(lambda v:v['cost']),' '.join('%s=%.4f'%(k,mean(lambda v:v['kinds'].get(k,0))) for k in K),'|',' '.join('%s=%.4f'%(t,mean(lambda v:v['terms'][t])) for t in ('args','think','text','write','read')))
