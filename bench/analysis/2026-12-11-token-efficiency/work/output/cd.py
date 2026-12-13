# Quantify state re-establishment in bash commands: leading cd (to cwd root vs subdir), export, source/activate, and whether a cd persists.
import sqlite3,re,collections,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
cwd={r:t.strip().split('\n')[1] for r,t in db.execute("select run,text from system where section='cwd' and seq=0")}
agg=collections.defaultdict(collections.Counter)
CD=re.compile(r'^\s*cd\s+("[^"]*"|\'[^\']*\'|\S+)\s*(&&|;|\n)\s*')
MID=re.compile(r'(?:&&|;|\n)\s*cd\s+(\S+)\s*(?:&&|;)')
EXP=re.compile(r'(?:^|&&|;|\n)\s*(export\s+[^;&\n]+|source\s+\S+|\.\s+\S+/activate\S*|conda activate \S+)\s*(?:&&|;|\n)?')
ex=[]
for rid,model,arm,src in db.execute("select id,model,arm,source from runs where exp not like '%direct' and source!='automationbench'"):
    a=agg[(model,src,arm)]; a['runs']+=1
    for tool,cmd,aj in db.execute("select tool,cmd,args_json from calls where run=?",(rid,)):
        if tool not in('bash','codemode'): continue
        a['calls']+=1
        if tool=='codemode':
            # count cd inside tools.bash commands
            for m in re.finditer(r'cd\s+[^\s&;]+\s*&&\s*',cmd): a['cd_chars']+=len(m.group(0)); a['cd_n']+=1
            continue
        m=CD.match(cmd)
        if m:
            a['cd_n']+=1; a['cd_chars']+=len(m.group(0))
            tgt=m.group(1).strip('"\'')
            if tgt.rstrip('/')==cwd[rid].rstrip('/'): a['cd_root']+=1
            elif tgt.startswith(cwd[rid]+'/') or not tgt.startswith('/'): a['cd_sub']+=1
            else: a['cd_other']+=1
        for m in MID.finditer(cmd): a['midcd']+=1
        for m in EXP.finditer(cmd):
            a['env_n']+=1;a['env_chars']+=len(m.group(1))
            if len(ex)<15 and model=='opus': ex.append(m.group(1)[:80])
        # absolute path prefix repeats of cwd
        a['abs_cwd_chars']+=cmd.count(cwd[rid]+'/')*(len(cwd[rid])+1)
        a['cmd_chars']+=len(cmd)
for k in sorted(agg):
    a=agg[k];n=a['runs']
    tok=a['cd_chars']*0.41
    print(*k,n,'calls',a['calls'],'cd',a['cd_n'],'root',a['cd_root'],'sub',a['cd_sub'],'other',a['cd_other'],'midcd',a['midcd'],'cdchars/run %.0f'%(a['cd_chars']/n),'cd$/run %.5f'%(tok*P[k[0]]/n),'env n',a['env_n'],'envchars/run %.0f'%(a['env_chars']/n),'abscwd chars/run %.0f'%(a['abs_cwd_chars']/n),'cmdchars/run %.0f'%(a['cmd_chars']/n))
print(ex)
