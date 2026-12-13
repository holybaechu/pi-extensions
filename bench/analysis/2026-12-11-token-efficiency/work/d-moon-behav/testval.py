import sys;sys.path.insert(0,'.')
from phases import *
for rid in sorted(runs):
    R=runs[rid]
    if R['source']!='swe-rebench' or R['model']!='opus' or R['arm']=='codemode': continue
    ks=turn_kinds(rid); kinds=[tk(k) for k in ks]
    et=[i for i,k in enumerate(kinds) if k=='edit_test']
    es=[i for i,k in enumerate(kinds) if k=='edit_src']
    if not et or not es: continue
    later_src=[i for i in es if i>et[0]]
    seg,pre=segcost(rid); tot=sum(seg)+pre
    tc=sum(seg[i] for i in et)
    after=sum(seg[i] for i in range(et[0],len(seg)) if kinds[i]!='final')
    print(rid,R['arm'][:4],R['task'][:14],R['status'][:3],'test turns',et,'src',es,'srcAfterTest',later_src,'testseg %.0f%% fromtest-to-end %.0f%%'%(100*tc/tot,100*after/tot))
