import sys,json,collections;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *
c=db()
rows=json.load(open('calls_lab.json'))
FAM={'cat':'view-whole','cat_n':'view-whole','cat_multi':'view-whole','cat_stdin':'view-whole','pi_read':'view-whole',
 'sed_range':'view-range','headtail':'view-range','headtail_multi':'view-range','awk_range':'view-range','pi_read_range':'view-range',
 'grep':'search','grep_ctx':'search-ctx','grep_files':'search','list':'list','meta':'list','git_show':'git','git_diff':'git','git_log':'git','git_status':'git','git_other':'git',
 'convert':'convert','py_convert':'convert','py_read':'convert','test':'test','edit':'edit-echo','py_write':'edit-echo'}
nr=collections.Counter();tot=collections.defaultdict(float)
for run,model,arm,source,*_,cost,turns in runs(c): tot[(model,arm,source)]+=cost;nr[(model,arm,source)]+=1
agg=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0.0,0.0]))
for x in rows:
    f=FAM.get(x['lab'],'other'); a=agg[(x['model'],x['source'],x['arm'])][f]; a[0]+=x['rc']; a[1]+=x['w']; a[2]+=x['r']
fams=['view-whole','view-range','search','search-ctx','list','git','convert','test','edit-echo','other']
print('model source arm | '+' | '.join(fams)+'  [chars/run ; % of arm cost (write+read)]')
for g,d in sorted(agg.items()):
    k=(g[0],g[2],g[1]); n=nr[k]; avg=tot[k]/n
    if g[1]=='automationbench': continue
    print(*g,'|',' | '.join(f"{d[f][0]/n/1000:.1f}k {100*(d[f][1]+d[f][2])/n/avg:.1f}%" for f in fams))
