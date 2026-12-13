import sys;sys.path.insert(0,'.')
from load import *
import statistics as st
def tk(ks):
    for k in ORDER+['final']:
        if k in ks: return k
def phases(rid):
    src=runs[rid]['source']; kinds=[tk(k) for k in turn_kinds(rid)]
    seg,pre=segcost(rid); n=len(kinds)
    main='edit_out' if src=='shellbench' else 'edit_src'
    eidx=[i for i,k in enumerate(kinds) if k==main]
    first=eidx[0] if eidx else n; last=eidx[-1] if eidx else n
    ph=collections.Counter(); ph['prefix']=pre
    for i,k in enumerate(kinds):
        if k=='final' and i==n-1: p='final'
        elif i<first:
            p='explore' if k in('look','git') else ('repro' if k in('edit_tmp','edit_test','run','test') else 'explore')
        elif i==first or k==main: p='fix'
        elif i<last: p='mid_'+('look' if k in ('look','git') else 'check')
        else: p='post_'+('look' if k in('look','git') else k)
        ph[p]+=seg[i]
    return ph,kinds,first,last
if __name__=='__main__':
    PH=['prefix','explore','repro','fix','mid_look','mid_check','post_test','post_run','post_look','post_edit_test','post_edit_tmp','post_edit_src','final']
    for src in ['swe-rebench','shellbench']:
      for m in ['opus','sonnet']:
        tot=collections.Counter(); totc=collections.Counter(); ncand=0; agg_cand=0; agg_cheap=0
        print('\n=====',m,src)
        print('task'.ljust(22),'cheap(arm,$)'.ljust(22),'cand$ x3', ' | phases delta cand_mean-cheap')
        for task in sorted({runs[r]['task'] for r in runs if runs[r]['source']==src}):
            rs=[r for r in runs if runs[r]['task']==task and runs[r]['model']==m]
            sol=[r for r in rs if runs[r]['status']=='solved']
            cand=[r for r in rs if runs[r]['arm']=='candidate']
            if not sol: print(task[:22],'no solved'); continue
            ch=min(sol,key=lambda r:runs[r]['cost'])
            pc,_,_,_=phases(ch)
            pcs=collections.Counter()
            for r in cand:
                p,_,_,_=phases(r); 
                for k in p: pcs[k]+=p[k]/len(cand)
            for k in PH: tot[k]+=pcs[k]-pc[k]; totc[k]+=pcs[k]
            agg_cand+=sum(pcs.values()); agg_cheap+=sum(pc.values())
            print(task[:22].ljust(22),('%s %.3f'%(runs[ch]['arm'][:4],runs[ch]['cost'])).ljust(14),' '.join('%.3f%s'%(runs[r]['cost'],'*' if runs[r]['status']=='solved' else ' ') for r in cand),'|',' '.join('%s%+.3f'%(k[:7],pcs[k]-pc[k]) for k in PH if abs(pcs[k]-pc[k])>0.004))
        print('TOTAL cand %.3f cheap %.3f gap %.3f (%.0f%%)'%(agg_cand,agg_cheap,agg_cand-agg_cheap,100*(agg_cand-agg_cheap)/agg_cand))
        print('  share of cand cost / share of gap:')
        for k in PH: print('   %-15s cand %5.1f%%  gap %+5.1f%% of cand cost'%(k,100*totc[k]/agg_cand,100*tot[k]/agg_cand))
