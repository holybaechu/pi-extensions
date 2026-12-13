"""Own classifier for shell commands / codemode scripts / Pi tool calls -> segment kinds."""
import re, json
HEREDOC=re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
def strip_heredocs(cmd):
    """return command text with heredoc bodies removed, and list of (header_line, body)"""
    lines=cmd.split('\n'); out=[]; bodies=[]; i=0
    while i<len(lines):
        ln=lines[i]; out.append(ln)
        ms=list(HEREDOC.finditer(ln))
        i+=1
        for m in ms:
            term=m.group(2); body=[]
            while i<len(lines) and lines[i].strip()!=term:
                body.append(lines[i]); i+=1
            i+=1
            bodies.append((ln,'\n'.join(body)))
    return '\n'.join(out),bodies
def tokenize(s):
    """split into list of tokens and operators; quotes kept as words"""
    toks=[];cur='';i=0;q=None;has=False
    while i<len(s):
        ch=s[i]
        if q:
            if ch==q: q=None
            elif ch=='\\' and q=='"' and i+1<len(s): cur+=s[i+1]; i+=1
            else: cur+=ch
            i+=1; continue
        if ch in '\'"': q=ch; has=True; i+=1; continue
        if ch=='\\' and i+1<len(s):
            if s[i+1]=='\n': i+=2; continue
            cur+=s[i+1]; i+=2; has=True; continue
        if ch=='#' and not cur and (not toks or toks[-1] in (';','\n','&&','||','|')):
            while i<len(s) and s[i]!='\n': i+=1
            continue
        for op in ('&&','||','|&',';;','2>&1','>>','>&','<<','|',';','\n','&','>','<','(',')'):
            if s.startswith(op,i):
                if cur or has: toks.append(cur); cur='';has=False
                toks.append(op if op!='|&' else '|'); i+=len(op); break
        else:
            if ch in ' \t':
                if cur or has: toks.append(cur); cur='';has=False
            else: cur+=ch
            i+=1
    if cur or has: toks.append(cur)
    return toks
SEP={';','\n','&&','||','&',';;','(',')'}
def segments(cmd):
    """-> list of pipelines; pipeline = list of stages; stage = dict(argv, redirect_out)"""
    text,bodies=strip_heredocs(cmd)
    toks=tokenize(text)
    pipes=[];stages=[];argv=[];redir=[]
    def end_stage():
        nonlocal argv,redir
        if argv: stages.append({'argv':argv,'out':redir})
        argv=[];redir=[]
    def end_pipe():
        nonlocal stages
        end_stage()
        if stages: pipes.append(stages)
        stages=[]
    i=0
    while i<len(toks):
        t=toks[i]
        if t in SEP: end_pipe()
        elif t=='|': end_stage()
        elif t in ('>','>>'):
            if i+1<len(toks): redir.append(toks[i+1]); i+=1
        elif t=='<':
            if i+1<len(toks): argv.append('<'+toks[i+1]); i+=1
        elif t=='<<':
            if i+1<len(toks): argv.append('<<HEREDOC'); i+=1
        elif t in ('2>&1','>&'):
            if t=='>&' and i+1<len(toks): i+=1
        else:
            # 2>/dev/null form: token like '2' followed by '>'
            if t in ('2','1') and i+1<len(toks) and toks[i+1] in ('>','>>'):
                i+=2; i+=1; continue
            argv.append(t)
        i+=1
    end_pipe()
    return pipes,bodies
WRAP={'sudo','timeout','env','time','nice','xargs','command','exec','stdbuf','unbuffer'}
def head_argv(argv):
    a=list(argv)
    while a:
        w=a[0]
        if re.match(r'^[A-Za-z_][A-Za-z0-9_]*=',w): a=a[1:]; continue
        if w in WRAP:
            a=a[1:]
            while a and (a[0].startswith('-') or re.match(r'^\d+[smh]?$',a[0])): a=a[1:]
            continue
        break
    return a
TEST=re.compile(r'^(pytest|py\.test|tox|nox|mvn|mvnw|\./mvnw|gradle|\./gradlew|gradlew|go|cargo|npm|npx|yarn|pnpm|bun|make|javac|java|tsc|jest|vitest|mocha|node|deno|rustc|gcc|g\+\+|cmake|ctest|dotnet|ruby|rspec|bundle|php|phpunit|composer|uv|poetry|hatch|sbt|swift|kotlinc|bazel|ant|bats)$')
FILEEXT=re.compile(r'\.[A-Za-z0-9]{1,6}$|/[^/]*$')
def isfile(w): return not w.startswith('-') and not w.startswith('<') and w not in ('',)
def stage_kind(argv,outs,bodies,first=True):
    a=head_argv(argv)
    if not a: return 'noop'
    w=a[0].split('/')[-1] if a[0].startswith('/') else a[0]
    args=a[1:]
    real_out=[o for o in outs if o not in ('/dev/null',) and not o.startswith('&')]
    if real_out and w not in ('cat',) and first: 
        if w in ('echo','printf','python','python3','sed','awk','jq','tee','head','tail','grep','rg','sort','cut','tr'): return 'edit'
    if w=='cd' or w=='pushd' or w=='popd' or w=='export' or w=='set' or w=='source' or w=='.': return 'noop'
    if w in ('cat','bat','less','more','zcat'):
        if real_out: return 'edit'
        files=[x for x in args if isfile(x) and not x.startswith('<<')]
        if any(x.startswith('<<') for x in args) or not files: return 'noop' if not first else 'cat_stdin'
        num='-n' in args
        return 'cat_multi' if len(files)>1 else ('cat_n' if num else 'cat')
    if w=='nl': return 'cat_n'
    if w in ('sed','gsed'):
        if any(x=='-i' or x.startswith('-i') or x=='--in-place' for x in args): return 'edit'
        if '-n' in args or any(re.match(r"^-n",x) for x in args):
            return 'sed_range'
        files=[x for x in args if isfile(x) and not re.search(r"[/;{}]|^s",x[:2])]
        return 'sed_range' if first else 'filter'
    if w in ('head','tail'):
        files=[x for x in args if isfile(x) and not re.match(r'^[+-]?\d+$',x)]
        if first and files: return 'headtail' if len(files)==1 else 'headtail_multi'
        return 'filter'
    if w=='awk' or w=='gawk':
        prog=' '.join(args)
        if first and re.search(r'NR\s*[<>=]',prog): return 'awk_range'
        return 'awk' if first else 'filter'
    if w in ('grep','egrep','fgrep','rg','ag','ack','zgrep') or (w=='git' and args[:1]==['grep']):
        if not first: return 'filter'
        aa=args[1:] if w=='git' else args
        if any(re.match(r'^-[A-Za-z]*l[A-Za-z]*$',x) or x in ('--files-with-matches','-c','--count','--files') for x in aa): return 'grep_files'
        ctx=any(re.match(r'^-[A-Za-z]*[ABC]\d*$',x) or re.match(r'^-[ABC]\d+',x) or x.startswith('--context') or x.startswith('--after') or x.startswith('--before') or re.match(r'^-\d+$',x) for x in aa)
        return 'grep_ctx' if ctx else 'grep'
    if w in ('find','fd','tree','ls','du','locate','fdfind'): return 'list' if first else 'filter'
    if w=='wc' or w=='file' or w=='stat': return 'meta' if first else 'filter'
    if w=='git':
        aa=list(args)
        while aa and aa[0] in ('-C','-c','--git-dir','--work-tree','--no-pager') :
            aa=aa[2:] if aa[0]!='--no-pager' else aa[1:]
        sub=[x for x in aa if not x.startswith('-')]
        s=sub[0] if sub else ''
        if s in ('show',): return 'git_show'
        if s in ('diff',): return 'git_diff'
        if s in ('log','blame','shortlog','reflog'): return 'git_log'
        if s in ('status',): return 'git_status'
        if s in ('ls-files','ls-tree'): return 'list'
        if s in ('apply','checkout','stash','add','commit','reset','restore','rm','mv'): return 'edit'
        return 'git_other'
    if w in ('python','python3','python3.11','python3.12','py'):
        if args and args[0] in ('-m',) and len(args)>1:
            if args[1] in ('pytest','unittest','tox','mypy','pip','compileall','py_compile','ruff','flake8','black'): return 'test' if args[1]!='pip' else 'setup'
        body=' '.join(b for h,b in bodies)
        code=body+' '+' '.join(args)
        if re.search(r"open\([^)]*['\"][wa]b?['\"]|write_text|\.write\(|os\.replace|shutil\.(copy|move)|\.save\(|to_csv|to_excel|json\.dump\(",code): return 'py_write'
        if re.search(r"import (pytest|unittest)|subprocess",code): return 'test'
        if args and isfile(args[0]) and args[0].endswith('.py') and not bodies: return 'test'
        if re.search(r"openpyxl|pdfplumber|PyPDF|pypdf|docx|email|pandas|read_excel|load_workbook|pdftotext",code): return 'py_convert'
        if re.search(r"open\(|read_text|readlines",code): return 'py_read'
        return 'py_other'
    if w in ('pip','pip3','apt','apt-get','apk','brew','conda','uv') : return 'setup'
    if TEST.match(w):
        if w=='node' and ('-e' in args or '-p' in args): return 'test'
        return 'test'
    if w in ('perl',) and any(x.startswith('-pi') or x=='-i' for x in args): return 'edit'
    if w in ('patch','tee','cp','mv','rm','mkdir','touch','chmod','ln','truncate','applypatch','apply_patch','dos2unix'): return 'edit'
    if w in ('echo','printf','true','false','test','[','sleep','which','type','pwd','whoami','date','env','uname','id','exit','return','read','for','do','done','if','then','fi','else','while','case','esac','in'):
        return 'noop'
    if w in ('pdftotext','pandoc','libreoffice','soffice','xlsx2csv','unzip','zipinfo','strings','xxd','od','hexdump','jq','csvlook','in2csv','docx2txt','catdoc','antiword','ripmime','munpack','mutool','qpdf','pdfinfo','base64'): return 'convert'
    if w in ('sort','uniq','cut','tr','xargs','column','paste','diff','cmp','comm'): return 'diff' if w in ('diff','cmp') and first else ('filter' if not first else 'other')
    if w in ('curl','wget'): return 'other'
    if w=='shellmode': return 'shellmode'
    return 'other'
READK={'cat','cat_n','cat_multi','cat_stdin','sed_range','headtail','headtail_multi','awk_range','grep','grep_ctx','grep_files','list','meta','git_show','git_diff','git_log','git_status','py_read','convert','pi_read','pi_read_range','diff'}
def classify_shell(cmd):
    pipes,bodies=segments(cmd)
    kinds=[]
    for st in pipes:
        ks=[stage_kind(s['argv'],s['out'],bodies,first=(j==0)) for j,s in enumerate(st)]
        k=ks[0]
        if k=='noop' and len(ks)>1: k=next((x for x in ks[1:] if x not in('noop','filter')),'noop')
        # cat x | head -> range
        if k in ('cat','cat_n') and any(s in ('filter',) for s in ks[1:]):
            nxt=head_argv(st[1]['argv'])[0] if len(st)>1 and head_argv(st[1]['argv']) else ''
            if nxt in ('head','tail','sed','awk'): k='sed_range'
            elif nxt in ('grep','egrep','rg'): k='grep'
        if k=='list' and len(st)>1:
            nxt=[head_argv(s['argv'])[0] for s in st[1:] if head_argv(s['argv'])]
            if any(n=='xargs' for n in nxt):
                # find | xargs grep
                for s in st[1:]:
                    a=s['argv']
                    if any(x in ('grep','egrep','rg') for x in a): k='grep_files' if any(re.match(r'^-[A-Za-z]*l',x) for x in a) else 'grep'
        kinds.append((k,st))
    return kinds,bodies
PRIO=['test','py_write','edit','setup','cat_multi','cat','cat_n','cat_stdin','py_convert','convert','py_read','headtail_multi','sed_range','awk_range','headtail','grep_ctx','git_show','git_diff','grep','grep_files','list','git_log','git_status','diff','meta','shellmode','py_other','awk','other','git_other']
def label(kinds):
    ks=[k for k,_ in kinds if k not in ('noop','filter')]
    if not ks: return 'noop',set()
    s=set(ks)
    for p in PRIO:
        if p in s: return p,s
    return ks[0],s
def js_strings_bash(script):
    """extract bash command strings from tools.bash({command: "..."}) in codemode JS"""
    out=[]
    for m in re.finditer(r'tools\.bash\(\s*\{\s*command\s*:\s*(["\'`])',script):
        q=m.group(1); i=m.end(); s=''
        while i<len(script):
            ch=script[i]
            if ch=='\\' and i+1<len(script):
                n=script[i+1]; s+={'n':'\n','t':'\t'}.get(n,n); i+=2; continue
            if ch==q: break
            if q=='`' and script.startswith('${',i):
                j=script.find('}',i); s+='VAR'; i=j+1; continue
            s+=ch; i+=1
        out.append(s)
    # commands built in variables: cmd = "..."; tools.bash({command: cmd})
    return out
def classify_call(tool,cmd,args_json):
    """-> (label, kindset)"""
    if tool=='read':
        try: a=json.loads(args_json)
        except Exception: a={}
        return ('pi_read_range' if ('offset' in a or 'limit' in a) else 'pi_read'),{'pi_read'}
    if tool in ('edit','write'): return 'edit',{'edit'}
    if tool=='codemode':
        cmds=js_strings_bash(cmd)
        ks=[]
        for c in cmds: ks+=classify_shell(c)[0]
        if re.search(r'tools\.(write|edit)\(',cmd): ks.append(('edit',None))
        for m in re.finditer(r'tools\.read\(\s*\{([^}]*)\}',cmd):
            ks.append(('pi_read_range' if re.search(r'offset|limit',m.group(1)) else 'pi_read',None))
        if not ks and 'tools.bash' in cmd: ks.append(('other',None))
        return label(ks)
    if tool.startswith('bash'):
        return label(classify_shell(cmd)[0])
    return 'mcp',{'mcp'}
