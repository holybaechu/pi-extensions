import sys, json, re, collections
K=sys.argv[1]
rows=json.load(open('D:/Projects/epsilon/.audit/edge3/work/d-moon-econ/prov_rows_%s.json'%K))
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
c=con()
cmds={}
for r in c.execute("select run,turn,idx,cmd from calls"): pass
def kind(cmd):
    if re.search(r'cat\s*>{1,2}\s*\S+\s*<<|tee\s+\S+\s*<<',cmd): return 'newfile-heredoc'
    if re.search(r'python3?\s+-\s*<<',cmd) and re.search(r'\.replace\(|write\(|write_text',cmd): return 'python-edit/write'
    if re.search(r'python3?\s+-\s*<<|python3?\s+-c',cmd): return 'python-other'
    if re.search(r'\bsed\s+-i|\bperl\s+-[pi]',cmd): return 'sed-edit'
    return 'other'
agg=collections.defaultdict(lambda: collections.Counter())
for rid,model,src,task,turn,n,nres,nown,head in rows:
    cmd=c.execute("select cmd from calls where run=? and turn=? order by idx",(rid,turn)).fetchone()[0] or ''
    k=kind(cmd)
    a=agg[(model,src)]; a[k+' n']+=n; a[k+' res']+=nres; a[k+' own']+=nown
for key in sorted(agg):
    a=agg[key]; tot=sum(v for kk,v in a.items() if kk.endswith(' n'))
    print(key, 'total arg chars',tot)
    for k in ('newfile-heredoc','python-edit/write','python-other','sed-edit','other'):
        print('   %-18s chars %6.0f%%  cov-res %5.1f%% of kind  own %5.1f%%'%(k,100*a[k+' n']/tot, 100*a[k+' res']/max(1,a[k+' n']),100*a[k+' own']/max(1,a[k+' n'])))
