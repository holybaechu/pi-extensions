# Replay of working-directory handling on Shellmode (candidate) bash calls, E1, per model x source.
# For each call: leading `cd X` prefix (with its && or ; or newline joiner). Classes:
#   init   - X resolves to the session's start dir (redundant today; every call starts there)
#   sticky - X resolves to the dir the previous call ended in (redundant under a sticky cwd), not init
#   new    - neither
# Breakage under a sticky cwd if the model did NOT adapt: a call that relies on starting in the start dir
#   (relative cd or relative path use with no leading absolute cd) while the previous call ended elsewhere.
import sqlite3,json,re,collections,posixpath,sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
TOK_PER_CHAR=0.44
PRICE={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
LEAD=re.compile(r'^\s*cd\s+("[^"]*"|\'[^\']*\'|[^\s;&|]+)\s*(&&|;|\n)\s*')
ANYCD=re.compile(r'(?:^|&&|;|\n|\|\|)\s*cd\s+("[^"]*"|\'[^\']*\'|[^\s;&|()]+)')
def res(base,x):
    x=x.strip('"\'')
    if x in ('~',): return '/root'
    if x.startswith('~/'): return posixpath.normpath('/root/'+x[2:])
    if x=='-' : return None
    return posixpath.normpath(x if x.startswith('/') else posixpath.join(base,x))
def strip_heredocs(cmd):
    # drop heredoc bodies so cds inside written files are not counted
    out=[];lines=cmd.split('\n');i=0
    while i<len(lines):
        l=lines[i]; out.append(l); m=re.search(r"<<-?\s*['\"]?(\w+)['\"]?",l); i+=1
        if m:
            tag=m.group(1)
            while i<len(lines) and lines[i].strip()!=tag: i+=1
            i+=1
    return '\n'.join(out)
def final_dir(start,cmd):
    d=start
    for m in ANYCD.finditer(strip_heredocs(cmd)):
        r=res(d,m.group(1))
        if r: d=r
    return d
runs=db.execute("select id,model,source,cost,turns from runs where arm='candidate' and exp not like '%direct' and source in ('swe-rebench','shellbench')").fetchall()
agg=collections.defaultdict(lambda: collections.Counter())
cost=collections.Counter(); nrun=collections.Counter()
examples=collections.defaultdict(list)
for rid,model,src,c,nt in runs:
    key=(model,src); cost[key]+=c; nrun[key]+=1
    init=db.execute("select text from system where run=? and section='cwd'",(rid,)).fetchone()[0].split('\n')[1].strip()
    pout,pw,pr=PRICE[model]
    calls=db.execute("select turn,idx,args_json from calls where run=? and tool='bash' order by turn,idx",(rid,)).fetchall()
    sticky=init
    for turn,idx,a in calls:
        cmd=json.loads(a).get('command','')
        later=max(nt-1-turn,0)
        dollars_per_tok=(pout+pw+pr*later)/1e6  # output once, then written to cache once and read on later turns (input-side size assumed equal)
        m=LEAD.match(cmd)
        A=agg[key]; A['calls']+=1
        if m:
            tgt=res(init,m.group(1)); tgt_sticky=res(sticky,m.group(1))
            toks=len(m.group(0))*TOK_PER_CHAR
            A['cd_calls']+=1; A['cd_tok']+=toks; A['cd_$']+=toks*dollars_per_tok
            if tgt==init: cls='init'
            elif tgt_sticky==sticky or tgt==sticky: cls='sticky'
            else: cls='new'
            A[cls+'_n']+=1; A[cls+'_$']+=toks*dollars_per_tok
            if not m.group(1).startswith(('/','~','"/',"'/")):
                A['relcd']+=1
                if sticky!=init and res(sticky,m.group(1))!=tgt: A['break_relcd']+=1; examples[key].append((rid,turn,cmd[:100],sticky))
        else:
            # relies on start dir if it uses a relative path token and the previous call ended elsewhere
            if sticky!=init:
                body=strip_heredocs(cmd)
                if re.search(r'(^|\s)(?![-/~$])[\w.][\w./-]*/[\w./-]+',body) or re.search(r'(^|\s)\.\S',body):
                    A['break_relpath']+=1; examples[key].append((rid,turn,cmd[:100],sticky))
        sticky=final_dir(sticky if not m or m.group(1).startswith(('/','~')) else sticky, cmd) if False else final_dir(init,cmd)
        A['ends_elsewhere']+= sticky!=init
for key in sorted(agg):
    A=agg[key]; per=lambda x: A[x]/nrun[key]; pct=lambda x: 100*A[x]/cost[key]
    print(key,'runs',nrun[key],'calls',A['calls'],'leading-cd',A['cd_calls'],
          '| init',A['init_n'],'sticky',A['sticky_n'],'new',A['new_n'],
          '| all-cd %.2f%% init %.2f%% sticky %.2f%% new %.2f%%'%(pct('cd_$'),pct('init_$'),pct('sticky_$'),pct('new_$')),
          '| ends-elsewhere',A['ends_elsewhere'],'relcd',A['relcd'],'break_relcd',A['break_relcd'],'break_relpath',A['break_relpath'])
for key in examples:
    print(key); [print('   ',e) for e in examples[key][:5]]
