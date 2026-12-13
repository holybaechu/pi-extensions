# git diff / git status calls on candidate coding runs: count, result size, and the part of diff output that restates
# text the session already has: '+' lines found verbatim (stripped, >=8 chars) in an earlier call's arguments, and
# ' '/'-' lines found in an earlier call's result. Cost of a result token: cache write once + reads on later turns.
import sqlite3,json,re,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PRICE={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
CPT={'swe-rebench':2.6,'shellbench':2.25}
runs=db.execute("select id,model,source,cost,turns,task from runs where arm=? and exp not like '%direct' and source in ('swe-rebench','shellbench')",(__import__('sys').argv[1] if len(__import__('sys').argv)>1 else 'candidate',)).fetchall()
A=collections.defaultdict(collections.Counter); cost=collections.Counter(); n=collections.Counter()
for rid,model,src,c,nt,task in runs:
    key=(model,src); cost[key]+=c; n[key]+=1
    po,pw,pr=PRICE[model]
    calls=db.execute("select turn,idx,cmd,args_json,result from calls where run=? order by turn,idx",(rid,)).fetchall()
    argl=set(); resl=set()
    for turn,idx,cmd,a,res in calls:
        cmdtxt=json.loads(a).get('command') or json.loads(a).get('code') or a
        res=res or ''
        if re.search(r'\bgit\s+(-C\s+\S+\s+)?diff\b',cmdtxt) and re.search(r'^diff --git',res,re.M):
            later=max(nt-1-turn,0); usd_per_tok=(pw+pr*later)/1e6
            lines=res.split('\n'); plus=minus=ctx=hdr=pr_=mr_=cr_=0
            for l in lines:
                L=len(l)+1
                if l.startswith(('diff --git','index ','--- ','+++ ','@@')): hdr+=L
                elif l.startswith('+'):
                    plus+=L
                    if len(l.strip('+ \t'))>=8 and l[1:].strip() in argl: pr_+=L
                elif l.startswith('-'):
                    minus+=L
                    if len(l[1:].strip())>=8 and l[1:].strip() in resl: mr_+=L
                elif l.startswith(' '):
                    ctx+=L
                    if len(l[1:].strip())>=8 and l[1:].strip() in resl: cr_+=L
            K=A[key]; K['diff_calls']+=1; K['diff_chars']+=len(res)
            K['diff_$']+=len(res)/CPT[src]*usd_per_tok
            K['plus_restated_$']+=pr_/CPT[src]*usd_per_tok; K['ctxminus_seen_$']+=(mr_+cr_)/CPT[src]*usd_per_tok
            K['plus']+=plus; K['plus_restated']+=pr_; K['minus']+=minus; K['ctx']+=ctx; K['hdr']+=hdr
            K['last_turns'] += (turn>=nt-3)
        if re.search(r'\bgit\s+(-C\s+\S+\s+)?status\b',cmdtxt): A[key]['status_calls']+=1
        for l in cmdtxt.split('\n'): 
            s=l.strip()
            if len(s)>=8: argl.add(s)
        for l in res.split('\n'):
            s=l.strip()
            if len(s)>=8: resl.add(s)
        # lines inside a heredoc python edit may be in escaped forms; also add unescaped variants
        for s in re.findall(r"(?:'|\")((?:[^'\"\\n]|\.){8,})(?:'|\")",cmdtxt):
            for part in s.encode().decode('unicode_escape',errors='ignore').split('\n'):
                if len(part.strip())>=8: argl.add(part.strip())
for key in sorted(A):
    K=A[key]; pct=lambda x:100*K[x]/cost[key]
    print(key,'runs',n[key],'diff calls',K['diff_calls'],'(in last 3 turns %d)'%K['last_turns'],'status calls',K['status_calls'],
          'diff chars/run %.0f'%(K['diff_chars']/n[key]),'| diff results %.2f%%'%pct('diff_$'),
          '| plus restated %.0f/%.0f chars -> %.2f%%'%(K['plus_restated'],K['plus'],pct('plus_restated_$')),'| ctx/minus already seen %.2f%%'%pct('ctxminus_seen_$'))
