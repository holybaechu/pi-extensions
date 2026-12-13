import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
import os
c=conn()
R={r[0]:r for r in runs(c)}
calls=collections.defaultdict(list)
for run,turn,idx,cmd,res in c.execute("select c.run,c.turn,c.idx,c.cmd,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct' order by c.run,c.turn,c.idx"):
    calls[run].append((turn,cmd or '',res or ''))
think=collections.defaultdict(dict)
for run,idx,th,tx in c.execute("select t.run,t.idx,t.thinking,t.text from turns t join runs r on r.id=t.run where r.source='shellbench'"):
    think[run][idx]=(th or '')+'\n'+(tx or '')
A=collections.defaultdict(collections.Counter)
PFX=re.compile(r'^\s*(?:\d+\s+)?(\./|/app/)')
def grouped(paths):
    # group by directory: "dir/: a, b, c"
    d=collections.OrderedDict()
    for p in paths:
        p=PFX.sub('',p).strip()
        dn,bn=os.path.split(p)
        d.setdefault(dn,[]).append(bn)
    return sum(len(k)+3+sum(len(b)+2 for b in v) for k,v in d.items())
for run,cl in calls.items():
    i,m,arm,task,st,cost,nt=R[run]
    key=(m,arm)
    A[key]['runs']+=1; A[key]['cost']+=cost
    for ci,(turn,cmd,res) in enumerate(cl):
        w=char_cost(m,nt,turn)
        later_cmd='\n'.join(x[1] for x in cl[ci+1:])
        later_res='\n'.join(x[2] for x in cl[ci+1:])
        later_hdr='\n'.join(l for l in later_res.split('\n') if line_class(l) in ('hdr','grep','content'))
        later_think='\n'.join(v for k,v in think[run].items() if k>=turn)
        blob=later_cmd+'\n'+later_hdr+'\n'+later_think
        plist=[]
        for l in res.split('\n'):
            if line_class(l)!='list': continue
            s=l.strip()
            if P_LSL.match(s) or P_TOTAL.match(s) or P_UNZIPL.match(l):
                A[key]['ls_ch']+=len(l)+1; A[key]['ls$']+=(len(l)+1)*w; continue
            p=PFX.sub('',s)
            if p.startswith('(') : continue
            plist.append(l)
            bn=os.path.basename(p.rstrip('/'))
            dn=os.path.dirname(p)
            A[key]['p_n']+=1; A[key]['p_ch']+=len(l)+1; A[key]['p$']+=(len(l)+1)*w
            used = bn and (bn in blob)
            globbed = (not used) and dn and re.search(re.escape(os.path.basename(dn))+r'/?(\*|"?\s|$|/\*)',later_cmd)
            if used: A[key]['used$']+=(len(l)+1)*w; A[key]['used_n']+=1
            elif globbed: A[key]['glob$']+=(len(l)+1)*w; A[key]['glob_n']+=1
            else: A[key]['unused$']+=(len(l)+1)*w; A[key]['unused_n']+=1
        if plist:
            orig=sum(len(l)+1 for l in plist)
            g=grouped(plist)
            A[key]['grp_saved$']+=(orig-g)*w; A[key]['grp_orig_ch']+=orig; A[key]['grp_new_ch']+=g
for key in sorted(A):
    a=A[key]; n=a['runs']; C=a['cost']
    print(key,'runs',n)
    print('  path lines/run %.0f chars/run %.0f $/run %.4f (%.1f%%); ls-l/unzip/total $/run %.4f (%.1f%%)'%(a['p_n']/n,a['p_ch']/n,a['p$']/n,100*a['p$']/C,a['ls$']/n,100*a['ls$']/C))
    print('  used %.1f%% of path$ (%d), globbed-later %.1f%% (%d), never-used %.1f%% (%d) -> never-used = %.1f%% of run cost'%(100*a['used$']/a['p$'],a['used_n'],100*a['glob$']/a['p$'],a['glob_n'],100*a['unused$']/a['p$'],a['unused_n'],100*a['unused$']/C))
    print('  grouping by dir: chars %.0f -> %.0f (%.0f%% cut), saves $/run %.4f = %.1f%% of run cost'%(a['grp_orig_ch']/n,a['grp_new_ch']/n,100*(1-a['grp_new_ch']/a['grp_orig_ch']),a['grp_saved$']/n,100*a['grp_saved$']/C))
