import sys;sys.path.insert(0,'.')
from phases import *
rows=[]
for rid in runs:
    if runs[rid]['source']!='swe-rebench': continue
    ph,kinds,f,l=phases(rid)
    seg,pre=segcost(rid); tot=sum(seg)+pre
    allk=turn_kinds(rid)
    wt=any('edit_test' in k for k in allk); rt=any('test' in k for k in allk)
    tmp=any('edit_tmp' in k for k in allk)
    post=sum(seg[i] for i in range(l+1,len(seg)) if kinds[i]!='final')
    testcost=sum(seg[i] for i,k in enumerate(allk) if 'edit_test' in k)
    rows.append((rid,runs[rid]['model'],runs[rid]['arm'],runs[rid]['task'],runs[rid]['status']=='solved',wt,rt,tmp,post/tot,testcost/tot,tot))
import statistics as st
for m in ['opus','sonnet']:
  for arm in ['candidate','default','codemode']:
    R=[r for r in rows if r[1]==m and r[2]==arm]
    print(m,arm,'n',len(R),'wrote_test %d/%d'%(sum(r[5] for r in R),len(R)),'ran_test %d'%sum(r[6] for r in R),'tmp %d'%sum(r[7] for r in R),
      'post-last-src share %.1f%%'%(100*sum(r[8]*r[10] for r in R)/sum(r[10] for r in R)),'testwrite share %.1f%%'%(100*sum(r[9]*r[10] for r in R)/sum(r[10] for r in R)))
  # solve rate by wrote_test, within task (paired)
  for flag,name in [(5,'wrote_test'),(6,'ran_test')]:
    a=[r for r in rows if r[1]==m and r[flag]]; b=[r for r in rows if r[1]==m and not r[flag]]
    print('  %s: yes solved %d/%d mean$ %.3f ; no solved %d/%d mean$ %.3f'%(name,sum(r[4] for r in a),len(a),st.mean([r[10] for r in a]) if a else 0,sum(r[4] for r in b),len(b),st.mean([r[10] for r in b]) if b else 0))
  # per task
  for task in sorted({r[3] for r in rows}):
    R=[r for r in rows if r[1]==m and r[3]==task]
    print('   %-28s'%task[:28],' '.join('%s%s%s'%(r[2][:2],'T' if r[5] else '-','+' if r[4] else 'x') for r in sorted(R,key=lambda r:r[2])))
