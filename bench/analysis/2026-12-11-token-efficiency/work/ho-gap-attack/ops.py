import sqlite3,re,statistics as st,json
from collections import defaultdict
SEG=re.compile(r"(?:&&|\|\||;|\n)")
def ops(arm,tool,cmd,args):
    if arm=='codemode': return max(1,len(re.findall(r"tools\.\w+\(",args or '')))
    if tool!='bash': return 1
    c=cmd or ''
    c=re.sub(r"<<-?\s*'?(\w+)'?.*?\n\1\b","HEREDOC",c,flags=re.S)
    segs=[s.strip() for s in SEG.split(c) if s.strip()]
    segs=[s for s in segs if not re.match(r"^cd\s",s) and not re.match(r"^(echo|printf)\s+['\"]?[=\-#]",s)]
    return max(1,len(segs))
for db in ['heldout','edge3']:
    c=sqlite3.connect(f'D:/Projects/epsilon/.audit/edge3/{db}.db')
    for model in ['opus','sonnet']:
        for arm in ['candidate','default','codemode']:
            R=c.execute("select id from runs where model=? and arm=? and source='swe-rebench' and exp not like '%direct%'",(model,arm)).fetchall()
            tot=defaultdict(float)
            for (rid,) in R:
                tt=c.execute("select count(*),sum(output),sum(cache_write),sum(cache_read),sum(c_output),sum(c_write),sum(c_read),sum(thinking_chars),sum(text_chars),sum(call_chars) from turns where run=?",(rid,)).fetchone()
                for k,v in zip(['turns','out','cw','cr','c_out','c_w','c_r','think','text','callc'],tt): tot[k]+=v or 0
                for tool,cmd,args,rc in c.execute("select tool,cmd,args_json,result_chars from calls where run=?",(rid,)):
                    tot['ops']+=ops(arm,tool,cmd,args); tot['calls']+=1; tot['resc']+=rc or 0
                # tool-call turns count
                tot['toolturns']+=c.execute("select count(*) from turns where run=? and n_calls>0",(rid,)).fetchone()[0]
            n=len(R)
            print(db,model,f'{arm:9s}',' '.join(f'{k}={tot[k]/n:.4g}' for k in ['turns','toolturns','calls','ops','out','think','callc','resc','cw','cr','c_out','c_w','c_r']), 'ops/toolturn %.2f'%(tot['ops']/tot['toolturns']))
