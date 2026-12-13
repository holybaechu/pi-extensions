import json,collections,re,sys,os,tarfile,sqlite3
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/edits')
from analyze import C,R,real_ops,is_edit,armcost,nruns
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
byrun=collections.defaultdict(list)
for c in C: byrun[c['run']].append(c)
full={}
for run,res,cmd in db.execute("select c.run,c.result,c.cmd from calls c join runs r on r.id=c.run where r.source='swe-rebench' order by c.run,c.turn,c.idx"):
    if 'diff --git' in res and re.search(r"git\s+(--no-pager\s+)?diff(?!\s+--stat)",cmd): full[run]=res
agg=collections.defaultdict(collections.Counter)
for run,r in R.items():
    g=(r['model'],r['source'],r['arm']); A=agg[g]
    cs=byrun[run]; ed=[c for c in cs if is_edit(c)]
    echars=sum(c['arg_chars'] for c in ed); ess=sum(o.get('ess_new',0) for c in ed for o in real_ops(c))
    if r['source']=='swe-rebench':
        if run in full:
            d=full[run]; plus=sum(len(l)-1 for l in d.split('\n') if l.startswith('+') and not l.startswith('+++'))
            minus=sum(len(l)-1 for l in d.split('\n') if l.startswith('-') and not l.startswith('---'))
            trunc=bool(re.search(r"truncated|lines omitted|Full output|\[\.\.\.",d))
            if not trunc:
                A['gd_runs']+=1; A['gd_plus']+=plus; A['gd_minus']+=minus; A['gd_echars']+=echars; A['gd_ess']+=ess
        A['runs']+=1; A['echars']+=echars; A['ess']+=ess
    else:
        p=r['trial']+'/verifier/capture.json'; t=r['trial']+'/verifier/judge-input.tar'
        size=0
        if os.path.exists(p) and os.path.exists(t):
            j=json.load(open(p)); names={x for x in j.get('added',[])+j.get('modified',[])}
            tf=tarfile.open(t)
            for m in tf.getmembers():
                if m.isfile() and any(m.name.endswith(x) for x in names) and '/output/' in m.name or (m.isfile() and any(m.name.endswith('/'+x) for x in names)):
                    size+=m.size
        A['runs']+=1; A['echars']+=echars; A['deliv']+=size; A['ess']+=ess
for g in sorted(agg):
    A=agg[g]
    if g[1]=='swe-rebench':
        print(g,'runs',A['runs'],'edit arg chars/run %.0f ess_new/run %.0f | runs w/ untruncated final git diff %d: +chars/run %.0f -chars/run %.0f edit chars/run %.0f -> amplification edit/plus %.2f, ess/plus %.2f'%(A['echars']/A['runs'],A['ess']/A['runs'],A['gd_runs'],A['gd_plus']/max(1,A['gd_runs']),A['gd_minus']/max(1,A['gd_runs']),A['gd_echars']/max(1,A['gd_runs']),A['gd_echars']/max(1,A['gd_plus']),A['gd_ess']/max(1,A['gd_plus'])))
    else:
        print(g,'runs',A['runs'],'edit chars/run %.0f deliverable bytes/run %.0f amplification %.2f ess/deliv %.2f'%(A['echars']/A['runs'],A['deliv']/A['runs'],A['echars']/max(1,A['deliv']),A['ess']/max(1,A['deliv'])))
