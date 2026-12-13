"""Replay counterfactuals on the candidate (and default) arms."""
import json,collections,re,sys,sqlite3
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/edits')
from verify import C,R,T,real_ops,is_edit,armcost,nruns,byrun,files_of,classify,skel,TEST
from drive import ops_for_call
OUTP={'opus':20,'sonnet':10}
A=collections.defaultdict(collections.Counter)
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
full={(r[0],r[1],r[2]):(r[3],r[4],r[5]) for r in db.execute("select c.run,c.turn,c.idx,c.tool,c.cmd,c.args_json from calls c join runs r on r.id=c.run where r.source!='automationbench'")}
for run,cs in byrun.items():
    r=R[run]; g=(r['model'],r['source'],r['arm']); a=A[g]
    prior_res=''
    for i,c in enumerate(cs):
        if is_edit(c):
            m=c['mult_arg']/2.45; mres=c['mult_res']/2.4; carry=(c['mult_arg']-OUTP[r['model']]/1e6)/2.45
            tool,cmd,aj=full[(c['run'],c['turn'],c['idx'])]
            fops=[o for o in ops_for_call(tool,json.loads(aj),cmd) if not o['method'].endswith(('nowrite','other','dyn'))]
            for o in fops:
                if o.get('kind')=='pair':
                    hunks=max(1,o.get('hunks',1)); old=o['old']; same=o.get('l_same',0)
                    sav=old+same-25*hunks
                    a['a_sav$']+=sav*m; a['a_pairs']+=1; a['a_hunks']+=hunks
                    # had numbered view of first old line?
                    fl=next((l.strip() for l in (o.get('oldtext') or '').split('\n') if len(l.strip())>=8),None)
                    if fl and re.search(r"(^|\n)\s*\d+[:\t-]\s*"+re.escape(fl[:40]),prior_res): a['a_numbered']+=1
                    # b: compact diff print cost
                    a['b1_cost$']+=(o.get('l_ess',0)+o.get('l_del',0)+60*hunks)*mres
                elif o.get('kind')=='whole':
                    a['d_whole_chars']+=o['new']
                if o.get('kind') in('pair','whole'):
                    a['d_sav$']+=max(0,(o.get('new',0)+o.get('old',0))-80)*carry
            # c: scaffold of py scripts
            for o in fops:
                if o.get('kind') in('script','pywrite') and o['method'].replace('cm-','')in('sh-py-replace','sh-py-write'):
                    npairs=sum(1 for x in fops if x.get('kind')=='pair' and 'py' in x['method'])
                    sav=o.get('scaffold',0)+o.get('comments',0)-30-40*npairs
                    # quoting of pair literals ~ 8 chars per literal (''' x2)
                    sav+=12*npairs
                    a['c_sav$']+=sav*m; a['c_scripts']+=1; a['c_scaf']+=o.get('scaffold',0)
            a['b2_cost$']+=sum(1 for o in fops if o.get('kind')=='pair')*60*mres
            a['edits']+=1
            # b: what verification would be avoided
            n=cs[i+1] if i+1<len(cs) else None; k=classify(n,files_of(c))
            if k in('reread','git-diff') and n:
                alone=n['turn']!=c['turn'] and T[(run,n['turn'])]['ncalls']==1
                tt=T[(run,n['turn'])]
                cost=n['result_chars']/2.4*n['mult_res']+n['arg_chars']/2.45*(n['mult_arg']-OUTP[r['model']]/1e6)+((tt['c_output']+tt['c_read']) if alone else n['arg_chars']/2.45*OUTP[r['model']]/1e6)
                a['b_sep$']+=cost; a['b_sep_n']+=1
            if c['tool']=='bash':
                s=skel(c)
                if not TEST.search(s) and re.search(r"git\s+(--no-pager\s+)?diff|(^|[\s;&|(])(grep|sed\s+-n|cat|nl|head|tail)\b|git\s+status",s):
                    a['b_incall$']+=c['result_chars']*mres
        prior_res+='\n'+(c['result'] or '')
for g in sorted(A):
    a=A[g]; P=lambda x:100*x/armcost[g]
    print(g,'edits',a['edits'])
    print('   (a) line-addressed: pairs %d hunks %d, gross saving $%.3f = %.2f%%; pairs whose old first line was already shown numbered: %d (%.0f%%)'%(a['a_pairs'],a['a_hunks'],a['a_sav$'],P(a['a_sav$']),a['a_numbered'],100*a['a_numbered']/max(1,a['a_pairs'])))
    print('   (b) avoided: separate verify $%.3f = %.2f%% (n=%d), in-call view/diff results $%.3f = %.2f%%; cost of printing diff per edit $%.3f = %.2f%%; cost of 1-line stat $%.3f = %.2f%%'%(a['b_sep$'],P(a['b_sep$']),a['b_sep_n'],a['b_incall$'],P(a['b_incall$']),a['b1_cost$'],P(a['b1_cost$']),a['b2_cost$'],P(a['b2_cost$'])))
    print('   (c) first-class edit replacing py scripts: scripts %d scaffold chars %d, net saving $%.3f = %.2f%%'%(a['c_scripts'],a['c_scaf'],a['c_sav$'],P(a['c_sav$'])))
    print('   (d) elide edit content from history after it is written (carry only): $%.3f = %.2f%%'%(a['d_sav$'],P(a['d_sav$'])))
