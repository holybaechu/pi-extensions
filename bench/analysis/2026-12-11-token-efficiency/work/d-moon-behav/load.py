# loader + per-segment cost attribution + call classifier (d-moon-behav)
import sqlite3, re, json, collections, pickle, os
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
E1=('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi')
P={'opus':dict(o=20,w=5,r=0.2,i=4),'sonnet':dict(o=10,w=2.5,r=0.1,i=2)}
PK='D:/Projects/epsilon/.audit/edge3/work/d-moon-behav/data.pkl'
def build():
    c=sqlite3.connect(DB,uri=True)
    runs={}
    for r in c.execute("select id,model,arm,task,source,rep,status,cost,turns,n_calls,c_warm from runs where exp in (?,?) and source in ('swe-rebench','shellbench')",E1):
        runs[r[0]]=dict(zip(['id','model','arm','task','source','rep','status','cost','turns','ncalls','warm'],r))
    T=collections.defaultdict(list)
    for r in c.execute("select run,idx,input,output,cache_read,cache_write,cost,c_output,c_read,c_write,n_calls,thinking,text,thinking_chars,text_chars,call_chars from turns order by run,idx"):
        if r[0] in runs: T[r[0]].append(dict(zip(['run','idx','inp','out','cr','cw','cost','co','crc','cwc','n','th','tx','thc','txc','cc'],r)))
    C=collections.defaultdict(list)
    for r in c.execute("select run,turn,idx,tool,cmd,args_json,result,result_chars,is_error,exit_code,truncated from calls order by run,turn,idx"):
        if r[0] in runs: C[(r[0],r[1])].append(dict(zip(['run','turn','idx','tool','cmd','args','res','rc','err','exit','trunc'],r)))
    pickle.dump((runs,dict(T),dict(C)),open(PK,'wb'))
if not os.path.exists(PK): build()
runs,T,C=pickle.load(open(PK,'rb'))

def segcost(rid):
    """cost per turn segment: own output + (next turn cache write share)+ later reads; prefix separately.
    returns list of seg costs aligned with turns, prefix cost"""
    ts=T[rid]; m=runs[rid]['model']; p=P[m]; n=len(ts)
    seg=[0.0]*n
    # tokens of segment i (written in turn i+1)
    W=[ts[i+1]['cw'] if i+1<n else ts[i]['out'] for i in range(n)]
    prefix_tok=ts[0]['cw']+ts[0]['cr']+ts[0]['inp']
    prefix=ts[0]['cwc']+ts[0]['crc']+ts[0]['inp']*p['i']/1e6
    for i in range(n):
        seg[i]+=ts[i]['co']
        if i+1<n: seg[i]+=ts[i+1]['cwc']+ts[i+1]['inp']*p['i']/1e6
        # reads of seg i in turns j>i+1
        seg[i]+=W[i]*p['r']/1e6*max(0,n-i-2)
        # prefix read in turns>=1
    prefix+=sum(ts[j]['cr'] for j in range(1,n))*0  # placeholder
    # prefix reads: cr of turn j minus sum of earlier segment tokens
    pre_reads=0.0
    for j in range(1,n):
        earlier=sum(W[k] for k in range(0,j-1))
        pre_reads+=max(0,ts[j]['cr']-earlier)*p['r']/1e6
    return seg,prefix+pre_reads

HDR=re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
def split_hd(cmd):
    out,bodies=[],[]; L=cmd.split('\n'); i=0
    while i<len(L):
        ln=L[i]; out.append(ln); m=HDR.search(ln)
        if m:
            d=m.group(2); b=[]; i+=1
            while i<len(L) and L[i].strip()!=d: b.append(L[i]); i+=1
            bodies.append((ln,'\n'.join(b)))
        i+=1
    return '\n'.join(out),bodies
PYW=re.compile(r"open\([^)]*['\"][wa]b?\+?['\"]|write_text\(|write_bytes\(|\.save\(|to_excel\(|to_csv\(|writeFileSync|shutil\.(copy|move)|os\.(rename|remove|replace)|json\.dump\(|\.writelines?\(")
TEST=re.compile(r"\b(pytest|py\.test|mvn|mvnw|gradlew?|go (test|build|vet|run)|cargo (test|build|check|run|clippy)|npm (test|run)|pnpm|npx|jest|vitest|tsc\b|unittest|tox\b|make\b|javac|bun test|ctest|uv run|ruff|mypy)")
REDIR=re.compile(r"(?<![0-9&<>=-])>>?\s*(?!/dev/|&)['\"]?([\w./$~{-][^\s;&|)'\"]*)")
def targets(cmd):
    """files written by a bash command (best effort)"""
    head,bodies=split_hd(cmd)
    nq=re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"","''",head)
    t=[m.group(1) for m in REDIR.finditer(nq)]
    for m in re.finditer(r"\bsed\s+(?:-[a-zA-Z]+\s+)*-i\S*\s+(?:'[^']*'|\"[^\"]*\"|\S+\s+)*?([\w./-]+\.\w+)",head): t.append(m.group(1))
    for m in re.finditer(r"\btee\s+(?:-a\s+)?([\w./-]+)",nq): t.append(m.group(1))
    for h,b in bodies:
        for m in re.finditer(r"open\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"][wa]",b): t.append(m.group(1))
        for m in re.finditer(r"(\w+)\s*=\s*['\"]([^'\"]+\.\w+)['\"]",b):
            if re.search(r"open\(\s*%s\s*,\s*['\"][wa]"%re.escape(m.group(1)),b) or re.search(r"%s\b[^\n]*write_text"%re.escape(m.group(1)),b): t.append(m.group(2))
        for m in re.finditer(r"Path\(['\"]([^'\"]+)['\"]\)\.write_text",b): t.append(m.group(1))
        if PYW.search(b) and not t: t.append('?py')
    return [x for x in t if x and not x.startswith('/dev')]
def is_tmp(f): return f.startswith('/tmp') or bool(re.search(r"(^|/)(repro|reproduce|check|debug|scratch|tmp|verify|demo)[\w-]*\.(py|js|ts|sh|java|rs|go)$",f,re.I))
def is_test(f): return bool(re.search(r"(^|/)(tests?|__tests__|spec)/|test_[\w]*\.py|_test\.(py|go|rs)|\.(spec|test)\.[jt]sx?|Test\w*\.java|Tests?\.java",f))
def call_kind(cl,source):
    tool=cl['tool']; cmd=cl['cmd'] or ''
    if tool in ('edit','write'):
        a=json.loads(cl['args'] or '{}'); f=a.get('path') or a.get('file_path') or ''
        return kind_of_target([f],source,'')
    if tool=='read': return 'look'
    if tool=='codemode':
        fs=re.findall(r"tools\.(?:edit|write)\(\{\s*path:\s*['\"`]([^'\"`]+)",cmd)
        if fs: return kind_of_target(fs,source,cmd)
        inner=[m[1] for m in re.findall(r"command:\s*([`'\"])((?:\\.|(?!\1).)*)\1",cmd,re.S)]
        ks=[bash_kind(x,source) for x in inner] or ['look']
        for k in ORDER:
            if k in ks: return k
        return 'look'
    if tool=='bash': return bash_kind(cmd,source)
    return 'other'
ORDER=['edit_src','edit_out','edit_test','edit_tmp','test','run','git','look']
def kind_of_target(fs,source,cmd):
    fs=[f for f in fs if f]
    if source=='shellbench':
        if any('/app/output' in f or f.startswith('output') for f in fs) or '/app/output' in cmd: return 'edit_out'
        return 'edit_tmp'
    if any(not is_tmp(f) and not is_test(f) and f!='?py' for f in fs): return 'edit_src'
    if any(is_test(f) and not f.startswith('/tmp') for f in fs): return 'edit_test'
    if '?py' in fs: return 'edit_src'
    return 'edit_tmp'
def bash_kind(cmd,source):
    head,bodies=split_hd(cmd)
    nq=re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"","''",head)
    t=targets(cmd)
    if t or re.search(r"\bsed\s+(-[a-zA-Z]*\s+)*-i|\bperl\s+-[a-z]*i|\bpatch\b|git apply",nq):
        k=kind_of_target(t or ['?py'],source,cmd)
        return k
    if source=='shellbench' and re.search(r"(cp|mv)\s[^\n]*/app/output",head): return 'edit_out'
    if TEST.search(nq): return 'test'
    if re.search(r"\b(python3?|node)\b",nq): return 'run'
    if re.search(r"(^|[;&|(]\s*)git\s",nq): return 'git'
    return 'look'
def turn_kinds(rid):
    src=runs[rid]['source']; out=[]
    for t in T[rid]:
        cl=C.get((rid,t['idx']),[])
        if not cl: out.append(['final']); continue
        out.append([call_kind(x,src) for x in cl])
    return out
