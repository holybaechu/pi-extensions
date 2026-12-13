import sqlite3, re, json, collections, statistics as st
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
c=sqlite3.connect(DB,uri=True)
E1=('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi')
runs={r[0]:dict(zip(['id','model','arm','task','source','status','cost','turns'],r)) for r in c.execute(
 "select id,model,arm,task,source,status,cost,turns from runs where exp in (?,?) and source in ('swe-rebench','shellbench')",E1)}
turns=collections.defaultdict(list)
for r in c.execute("select run,idx,output,cache_read,cache_write,input,cost,c_output,c_read,c_write,n_calls,thinking_chars,text_chars,call_chars from turns order by run,idx"):
    if r[0] in runs: turns[r[0]].append(dict(zip(['run','idx','out','cr','cw','inp','cost','co','cr_c','cw_c','n','th','tx','cc'],r)))
calls=collections.defaultdict(list)
for r in c.execute("select run,turn,idx,tool,cmd,args_json,result,result_chars,truncated from calls order by run,turn,idx"):
    if r[0] in runs: calls[(r[0],r[1])].append(dict(zip(['run','turn','idx','tool','cmd','args','res','rc','trunc'],r)))
TEST=re.compile(r"\b(pytest|py\.test|mvn|mvnw|gradlew?|go (test|build|vet|run)|cargo (test|build|check|run)|npm (test|run)|npx (jest|vitest|tsc|mocha)|jest|vitest|tsc\b|unittest|tox\b|make\b|javac|dotnet (test|build)|bun test|phpunit|rspec|ctest|uv run)")
WRITE=re.compile(r"(sed -i|perl -[a-z]*i|\bpatch\b|git apply|\btee\b +[^-/]|\bcp\b|\bmv\b|write_text|open\([^)]*['\"][wa]|\.save\(|to_excel|to_csv|writeFileSync|json\.dump\(|\bwb\.save|doc\.save|>>?\s*(?!/dev/|&|/tmp)[\w./$\"'{-])")
def strip_quotes(s):  # remove heredoc bodies roughly? keep
    return s
def kind_text(t):
    if WRITE.search(t): return 'edit'
    if TEST.search(t): return 'test'
    if re.search(r"\b(python3?|node)\b",t): return 'run'
    if re.search(r"\bgit\b",t): return 'git'
    return 'look'
def call_kind_old(cl):
    tool=cl['tool']; cmd=cl['cmd'] or ''
    if tool in ('edit','write'): return 'edit'
    if tool=='read': return 'look'
    if tool=='codemode':
        if re.search(r"tools\.(edit|write)\(",cmd): return 'edit'
        inner=' '.join(re.findall(r"tools\.bash\(\{\s*command:\s*([`'\"])(.*?)\1",cmd,re.S) and [m[1] for m in re.findall(r"tools\.bash\(\{\s*command:\s*([`'\"])(.*?)\1",cmd,re.S)])
        if re.search(r"tools\.read\(",cmd) and not inner: return 'look'
        return kind_text(inner or cmd)
    # bash: drop heredoc body only for classification of writes? heredoc writing file is edit (kept)
    return kind_text(cmd)
ORDER=['edit','test','run','git','look']
def turn_kind(run,t):
    cl=calls.get((run,t['idx']),[])
    if not cl: return 'final'
    ks=[call_kind(x) for x in cl]
    for k in ORDER:
        if k in ks: return k
P={'opus':(20,5,0.2,4),'sonnet':(10,2.5,0.1,2)}
exec(open('cls2.py').read())
