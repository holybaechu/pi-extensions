# Counterfactual: write-call results reduced. A: drop result lines whose value echoes an argument (or derived copies body_html/snippet). B: id-only ack per invocation.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from catcost import *
BS=chr(92)
def norm(s): return re.sub(r'\s+',' ',s.replace(BS+'n',' ').replace(BS+'"','"')).strip().strip('"')
IDKEY=re.compile(r'^\s*-?\s*(id|Id|key|message_id|thread_id|conversation_id|row_id|success|error|status)\b')
def tag(l,cmd,cn):
    if IDKEY.match(l): return 'ID'
    m=re.match(r'^\s*(?:-\s*)?"?([\w.|\[\]{},]+)"?:\s*(.*)$',l)
    if m:
        k,v=m.group(1),norm(m.group(2))
        if k.startswith(('body_html','snippet')): return 'ECHO'
        if len(v)>=12 and (v in cn or v[:60] in cn): return 'ECHO'
        if 0<len(v)<12 and re.search(r'--\w+[ =]["\']?'+re.escape(v),cmd): return 'ECHO'
    return ''
def echo_split(cmd,res):
    cn=norm(cmd); echo=0
    n_inv=max(1,len(re.findall(r'success',res)))
    for l in res.split('\n'):
        t=tag(l,cmd,cn)
        if t=='ECHO': echo+=len(l)+1
        elif not t:
            for s in re.findall(r'"([^"]{20,})"',l):
                if norm(s)[:60] in cn: echo+=len(s)+2
    return echo,n_inv
if __name__=='__main__':
    R=runs(c,"source='automationbench' and arm='candidate'")
    for model in ['opus','sonnet']:
        tot=sum(r['cost'] for r in R if r['model']==model)
        sA=sB=wr=0; nw=0; head_try=0; head_fail=0
        for r in R:
            if r['model']!=model: continue
            T,C=percall(r)
            for x in C:
                if label(x) not in ('write','read+write'): continue
                nw+=1; res=x['result'] or ''; cmd=x['cmd'] or ''
                if x['result_chars']==0 or x['rtok']==0: continue
                tpc=x['rtok']/x['result_chars']; unit=x['rcost']/x['rtok']
                e,n=echo_split(cmd,res)
                sA+=e*tpc*unit
                sB+=max(0,x['result_chars']-n*60)*tpc*unit
                wr+=x['rcost']
                if re.search(r'\|\s*head|>\s*/dev/null|\|\s*grep|\|\s*jq|\|\s*cut',cmd): head_try+=1; head_fail+= x['result_chars']>400
        print(model,'write calls',nw,'write result $%.3f = %.1f%%'%(wr,100*wr/tot),'| A echo-drop saves $%.3f = %.1f%%'%(sA,100*sA/tot),'| B id-ack saves $%.3f = %.1f%%'%(sB,100*sB/tot),'| piped/suppressed tries',head_try,'still >400 chars',head_fail)
