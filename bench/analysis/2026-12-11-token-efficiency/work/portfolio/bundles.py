# Bundle sizes per cell and per-task geometric mean (benchmark weighting) from joint.pkl.
# Each lever: allocation key per run, scaled so the cell total equals the stated % of cell cost.
import pickle, collections, math
R=pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/portfolio/joint.pkl','rb'))
CELLS=[('opus','swe-rebench'),('opus','shellbench'),('sonnet','swe-rebench'),('sonnet','shellbench')]
def key_det(name):
    return lambda x: sum(v for k,v in x['d'].items() if k==name or k==name+'_fin')
K={
 'C1':  lambda x: x['d'].get('C1_ex',0)+x['d'].get('C1c',0)+x['d'].get('C1c_fin',0),
 'W1':  lambda x: x['d'].get('W1',0),
 'LG':  key_det('LG'),
 'LS':  lambda x: key_det('LS')(x)-key_det('LG')(x),
 'P1':  lambda x: x['d'].get('P1',0),
 'DOCS':lambda x: key_det('DOCS')(x)+x['d'].get('P1nd',0)-x['d'].get('P1',0),
 'CAPFIX': lambda x: x['cost'],
 'FIN': lambda x: x['F'],
 'S1':  lambda x: key_det('S1')(x),
 'BEH': lambda x: x['cost'],
}
# % of cell cost per lever per bundle: [opus swe, opus sb, sonnet swe, sonnet sb]
B={
 'a':   {'C1':[1.57,1.45,1.62,1.46],'W1':[0,0,1.30,0],'LG':[0,1.32,0.07,1.26],'P1':[0.70,0.10,1.69,0.15],'CAPFIX':[0,0.2,0,0.15]},
 'a_lo':{'C1':[0.9,0.9,1.0,0.9],'W1':[0,0,0.2,0],'LG':[0,1.1,0,1.1],'P1':[0.3,0,0.8,0],'CAPFIX':[0,0,0,0]},
 'a_hi':{'C1':[2.1,1.9,2.2,1.9],'W1':[0.1,0,2.6,0],'LG':[0,1.5,0.1,1.5],'P1':[0.94,0.15,2.0,0.2],'CAPFIX':[0,0.85,0,0.35]},
}
B['a+gray']=dict(B['a']); B['a+gray']['DOCS']=[0.58,0.48,0.72,0.57]
B['b']=dict(B['a+gray'])
B['b'].update({'FIN':[1.7,4.6,2.3,3.8],'S1':[1.58,0.98,1.84,1.36],'LS':[0,0.8,0,0.8],'BEH':[2.0+0.55-0.1,0,0.7,0]})
B['b_lo']=dict(B['a_lo']); B['b_lo'].update({'FIN':[0.3,1.6,0.1,0.3],'S1':[-0.5,-1.6,-0.4,-2.4],'LS':[0,0.5,0,0.5],'BEH':[0.5,0,0.2,0]})
B['c']=dict(B['a_hi']); B['c'].update({'DOCS':[0.58,0.48,0.72,0.57],'FIN':[4.5,10.3,7.8,10.9],'S1':[2.2,1.07,2.34,1.26],'LS':[0,1.2,0,1.1],'BEH':[10.5,0,1.3,0]})
def run(bname):
    spec=B[bname]; sav=collections.defaultdict(float)
    for lever,pcts in spec.items():
        for ci,(m,s) in enumerate(CELLS):
            rs=[(rid,x) for rid,x in R.items() if x['model']==m and x['src']==s]
            C=sum(x['cost'] for _,x in rs); W=sum(K[lever](x) for _,x in rs)
            tgt=pcts[ci]/100*C
            if W==0: continue
            for rid,x in rs: sav[rid]+=tgt*K[lever](x)/W
    out={}
    for m in ('opus','sonnet'):
        cellp=[]
        for s in ('swe-rebench','shellbench'):
            rs=[(rid,x) for rid,x in R.items() if x['model']==m and x['src']==s]
            cellp.append(100*sum(sav[r] for r,_ in rs)/sum(x['cost'] for _,x in rs))
        tasks=collections.defaultdict(lambda:[0.0,0.0])
        for rid,x in R.items():
            if x['model']!=m: continue
            tasks[x['task']][0]+=x['cost']; tasks[x['task']][1]+=sav[rid]
        lg=[math.log(1-v[1]/v[0]) for v in tasks.values()]
        gm=math.exp(sum(lg)/len(lg))
        out[m]=(cellp,100*(1-gm),len(tasks),min(100*v[1]/v[0] for v in tasks.values()),max(100*v[1]/v[0] for v in tasks.values()))
    return out
for b in ('a_lo','a','a_hi','a+gray','b_lo','b','c'):
    o=run(b)
    print(b, ' | '.join('%s swe %.2f sb %.2f  geo20 %.2f%% (tasks=%d, per-task %.1f..%.1f)'%(m,o[m][0][0],o[m][0][1],o[m][1],o[m][2],o[m][3],o[m][4]) for m in o))
