"""Call classifier for edge3 (turns focus). Labels each tool call with a set of kinds, then a primary kind.
Kinds: NAV LS/find, SEARCH grep/rg, READ cat/sed -n/head/read tool, EDIT file write, TEST build/test/run,
GIT, PY (python/node inline analysis without writes), CONVERT (pdf/xlsx/docx tools), INSTALL, MCP, NOOP (cd/echo), OTHER."""
import re, json, sqlite3
DB = 'file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
def db(): return sqlite3.connect(DB, uri=True)

HD = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
def strip_heredocs(cmd):
    """returns (command text without heredoc bodies, list of (head_line, body))"""
    out, bodies = [], []
    lines = cmd.split('\n'); i = 0
    while i < len(lines):
        ln = lines[i]; out.append(ln)
        m = HD.search(ln)
        if m:
            d = m.group(2); body = []; i += 1
            while i < len(lines) and lines[i].strip() != d:
                body.append(lines[i]); i += 1
            bodies.append((ln, '\n'.join(body)))
        i += 1
    return '\n'.join(out), bodies

def split_segments(s):
    """quote-aware split on ; && || | newline. returns list of (segment, after_pipe)"""
    segs, cur, q, i, pipe = [], [], None, 0, False
    while i < len(s):
        ch = s[i]
        if q:
            if ch == '\\' and q == '"' and i+1 < len(s): cur.append(s[i:i+2]); i += 2; continue
            if ch == q: q = None
            cur.append(ch); i += 1; continue
        if ch in "'\"": q = ch; cur.append(ch); i += 1; continue
        if ch == '\\' and i+1 < len(s): cur.append(s[i:i+2]); i += 2; continue
        two = s[i:i+2]
        if two in ('&&', '||'):
            segs.append((''.join(cur), pipe)); cur = []; pipe = False; i += 2; continue
        if ch == '|':
            segs.append((''.join(cur), pipe)); cur = []; pipe = True; i += 1; continue
        if ch in ';\n':
            segs.append((''.join(cur), pipe)); cur = []; pipe = False; i += 1; continue
        cur.append(ch); i += 1
    segs.append((''.join(cur), pipe))
    return [(a.strip(), p) for a, p in segs if a.strip()]

WRITE_RE = re.compile(r"(?<![0-9&])>>?\s*(?!&|/dev/null)([^\s;|&]+)")
PYWRITE = re.compile(r"open\([^)]*['\"][wa]b?['\"]|\.write_text\(|\.write\(|\.save\(|to_csv\(|to_excel\(|writeFileSync|shutil\.(copy|move)|os\.(rename|remove)|json\.dump\(|\.to_json\(")
TESTW = {'pytest','mvn','mvnw','./mvnw','gradle','./gradlew','gradlew','cargo','make','tsc','jest','vitest','javac','java','dotnet','go','npm','npx','yarn','pnpm','bun','deno','tox','nox','rustc','ctest','cmake','mocha','ruby','rspec','bundle','php','phpunit','sbt','swift','unittest'}
NAVW = {'ls','find','tree','du','wc','file','stat','realpath','dirname','basename','fd','readlink'}
SEARCHW = {'grep','rg','egrep','fgrep','ag','ack','zgrep'}
READW = {'cat','head','tail','nl','less','more','bat','xxd','od','strings','jq','column','diff','cmp','tac','hexdump','unzip','zcat'}
CONVW = {'pdftotext','pdfinfo','libreoffice','soffice','pandoc','xlsx2csv','docx2txt','in2csv','csvlook','pdftohtml','mutool','qpdf','catdoc','antiword','unrtf','textutil','msgconvert','munpack','ripmime','xmllint','html2text','lynx','w3m'}
NOOPW = {'cd','pwd','echo','printf','export','set','true','false','source','.','sleep','exit','env','which','type','command','date','whoami','id','uname','hostname','printenv','unset','shopt','trap','wait','test','[','[[','sort','uniq','cut','tr','xargs','awk','sed','paste','fold','fmt','rev','tee','timeout','time','sudo','nohup','then','else','fi','do','done','for','while','if','case','esac','{','}','(',')','local','return','break','continue','read','let','declare','mapfile','IFS'}
FSW = {'mkdir','cp','mv','rm','touch','chmod','ln','rmdir','install','patch'}

def seg_kinds(seg, after_pipe, bodies_text):
    k = set()
    s = seg.lstrip('({! ')
    toks = s.split()
    # strip env assignments and wrappers
    while toks and (re.match(r'^[A-Za-z_][A-Za-z0-9_]*=', toks[0]) or toks[0] in ('timeout','time','sudo','nohup','env','command','exec','then','do','else','{','(')):
        t = toks.pop(0)
        if t == 'timeout' and toks and re.match(r'^[0-9.]+[smh]?$', toks[0]): toks.pop(0)
    if not toks: return k
    w = toks[0].strip('"\'')
    base = w.split('/')[-1]
    # write redirect anywhere
    m = WRITE_RE.search(re.sub(r"'[^']*'|\"[^\"]*\"", "''", s))
    if m and base not in ('python','python3','node'):
        tgt = m.group(1)
        if not tgt.startswith('/tmp') and tgt not in ('/dev/stderr','/dev/stdout'): k.add('EDIT')
        else: k.add('TMPW')
    if after_pipe and base in ('grep','head','tail','sort','uniq','wc','cut','awk','sed','tr','less','cat','column','xargs','nl','jq','tee'):
        if base == 'xargs' and len(toks) > 1:
            b2 = toks[1].split('/')[-1]
            if b2 in SEARCHW: k.add('SEARCH')
            elif b2 in READW: k.add('READ')
            elif b2 in ('sed',) and '-i' in toks: k.add('EDIT')
        return k  # filter
    if base == 'git':
        sub = toks[1] if len(toks) > 1 else ''
        if sub == 'grep': k.add('SEARCH')
        elif sub in ('apply','checkout','restore','am','commit','add','reset','mv','rm'): k.add('EDIT' if sub in ('apply','checkout','restore') else 'GIT')
        elif sub == 'stash': k.add('GIT')
        else: k.add('GIT')
        return k
    if base == 'shellmode': k.add('MCP'); return k
    if base in ('python','python3','py','node','perl','ruby') or base.startswith('python3.'):
        args = ' '.join(toks[1:])
        if base == 'perl' and re.search(r'-\w*i', args): k.add('EDIT'); return k
        if re.search(r'(^|\s)-m\s+(pytest|unittest)|pytest|manage\.py\s+test|setup\.py\s+test|runtests', args): k.add('TEST'); return k
        if re.search(r'(^|\s)-m\s+pip\b', args): k.add('INSTALL'); return k
        inline = ('-c' in toks[1:3]) or args.strip() in ('-', '') or '<<' in s
        if inline:
            body = bodies_text + ' ' + args
            if PYWRITE.search(body): k.add('EDIT')
            else:
                k.add('PY')
                if re.search(r'openpyxl|docx|pdfplumber|PyPDF|pypdf|fitz|xlrd|pandas|email\.|mailbox|zipfile|ElementTree|csv\b|xml', body): k.add('CONVERT')
            return k
        # running a script file
        if re.search(r'\.(py|js|mjs|ts|rb|pl)\b', args): k.add('TEST'); return k
        k.add('PY'); return k
    if base == 'uv' and len(toks)>1 and toks[1]=='run': k.add('TEST'); return k
    if base in ('pip','pip3','apt','apt-get','uv','conda','brew','apk'): k.add('INSTALL'); return k
    if base == 'sed':
        if re.search(r'(^|\s)-[a-zA-Z]*i', ' '.join(toks[1:])): k.add('EDIT')
        else: k.add('READ')
        return k
    if base == 'awk': k.add('READ'); return k
    if base in TESTW or base.startswith('./') and base not in ('./',):
        if base in ('npm','yarn','pnpm') and len(toks) > 1 and toks[1] in ('install','i','ci','add'): k.add('INSTALL')
        else: k.add('TEST')
        return k
    if w.startswith('./') or w.startswith('/') and base not in NAVW|SEARCHW|READW: k.add('TEST'); return k
    if base in SEARCHW: k.add('SEARCH'); return k
    if base in NAVW: k.add('NAV'); return k
    if base in READW:
        if base == 'cat' and ('EDIT' in k or '<<' in s): return k
        k.add('READ'); return k
    if base in CONVW: k.add('CONVERT'); return k
    if base in FSW:
        if base in ('patch',): k.add('EDIT')
        elif base in ('cp','mv','rm','touch','mkdir','ln'): k.add('FS')
        return k
    if base == 'tee' or base == 'cat': return k
    if base in NOOPW: return k
    if base in ('apply_patch','applypatch'): k.add('EDIT'); return k
    k.add('OTHER'); return k

def bash_kinds(cmd):
    text, bodies = strip_heredocs(cmd or '')
    ks = set(); nseg = 0
    btxt = '\n'.join(b for _, b in bodies)
    for seg, p in split_segments(text):
        kk = seg_kinds(seg, p, btxt if '<<' in seg else '')
        # heredoc into cat > file
        mw = WRITE_RE.search(seg)
        if '<<' in seg and re.match(r'\s*cat\b', seg) and mw and not mw.group(1).startswith('/tmp'): kk.add('EDIT')
        if '<<' in seg and re.match(r'\s*tee\b', seg): kk.add('EDIT')
        if kk - {'TMPW'}: nseg += 1
        ks |= kk
    ks.discard('TMPW')
    if not ks: ks.add('NOOP')
    return ks, max(nseg, 1)

JSSTR = r"(`(?:[^`\\]|\\.)*`|\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*')"
def js_unq(s):
    b = s[1:-1]
    return b.replace('\\n', '\n').replace('\\"', '"').replace("\\'", "'").replace('\\\\', '\\')

def codemode_kinds(script):
    ks = set(); n = 0; inner = []
    for m in re.finditer(r"tools\.(\w+)\s*\(", script):
        t = m.group(1); n += 1
        if t == 'bash':
            mm = re.compile(r"command\s*:\s*" + JSSTR, re.S).search(script, m.end())
            if mm and mm.start() - m.end() < 200:
                c = js_unq(mm.group(1)); k, _ = bash_kinds(c); ks |= k; inner.append(('bash', c))
            else: ks.add('TEST'); inner.append(('bash', '?'))
        elif t == 'read': ks.add('READ'); inner.append(('read', ''))
        elif t in ('edit', 'write'): ks.add('EDIT'); inner.append((t, ''))
        elif t in ('grep',): ks.add('SEARCH')
        elif t in ('find','ls'): ks.add('NAV')
        else: ks.add('MCP')
    # loops over tools in JS: count static occurrences; flag loop
    if re.search(r"\bfor\s*\(|\.map\(|Promise\.all|forEach", script): ks.add('LOOP')
    if not ks: ks.add('NOOP')
    return ks, max(n, 1), inner

def call_kinds(tool, cmd, args_json):
    if tool in ('bash', 'bash_placeholder'):
        return bash_kinds(cmd)[0]
    if tool == 'read': return {'READ'}
    if tool in ('edit', 'write'): return {'EDIT'}
    if tool == 'codemode':
        return codemode_kinds(cmd or '')[0] - {'LOOP'}
    if tool.startswith('mcp__'): return {'MCP'}
    return {'OTHER'}

def primary(ks):
    ks = set(ks) - {'NOOP', 'LOOP'}
    if not ks: return 'noop'
    if 'MCP' in ks: return 'mcp'
    if 'EDIT' in ks and 'TEST' in ks: return 'edit+test'
    if 'EDIT' in ks: return 'edit'
    if 'TEST' in ks: return 'test'
    if 'INSTALL' in ks: return 'install'
    if 'CONVERT' in ks: return 'convert'
    if 'PY' in ks: return 'py'
    look = ks & {'READ','SEARCH','NAV'}
    if look:
        if look == {'NAV'}: return 'nav'
        if 'READ' in look and 'SEARCH' in look: return 'read+search'
        if 'READ' in look: return 'read'
        return 'search'
    if 'GIT' in ks: return 'git'
    if 'FS' in ks: return 'fs'
    return 'other'
