"""Edit-method parser for coding runs. Produces ops.jsonl: one row per edit op, plus calls.jsonl per call."""
import sqlite3,json,re,io,tokenize,os,tarfile
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
OUT='D:/Projects/epsilon/.audit/edge3/work/edits/'
HD=re.compile(r"<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")

def heredocs(cmd):
    """return list of (header_line, body, delim) and skeleton (cmd without bodies)"""
    lines=cmd.split('\n'); i=0; out=[]; skel=[]
    while i<len(lines):
        ln=lines[i]; skel.append(ln); i+=1
        if '<<<' in ln: lnx=ln.replace('<<<','')
        else: lnx=ln
        for m in HD.finditer(lnx):
            d=m.group(3); body=[]
            while i<len(lines) and (lines[i].strip() if m.group(1) else lines[i])!=d:
                body.append(lines[i]); i+=1
            i+=1
            out.append((ln,'\n'.join(body),d))
    return out,'\n'.join(skel)

def affix(a,b):
    p=0;n=min(len(a),len(b))
    while p<n and a[p]==b[p]: p+=1
    s=0
    while s<n-p and a[-1-s]==b[-1-s]: s+=1
    return p,s

COMMENT_LINE=re.compile(r"^\s*(#(?!include|!|\[)|//|/\*|\*(?!\*)|\*/|<!--|--\s)")
CODE_EXT=re.compile(r"\.(py|js|ts|tsx|jsx|java|kt|go|rs|rb|c|cc|cpp|h|hpp|cs|scala|php|sh|swift|groovy)$")
def comment_chars(text,path):
    if not path or not CODE_EXT.search(path): return 0
    return sum(len(l)+1 for l in text.split('\n') if COMMENT_LINE.match(l))

def pair(old,new):
    p,s=affix(old,new)
    return dict(old=len(old),new=len(new),ess_new=len(new)-p-s,deleted=len(old)-p-s,restated_new=p+s,restated_old=p+s)

OLDN=re.compile(r"(old|find|search|anchor|before|target|pattern|orig|marker|needle|src_?str|match)",re.I)
NEWN=re.compile(r"(new|repl|after|insert|add|block|code|snippet|content|text|body|patch|method|func|test|fix|doc|header|import|line|section|stub|helper|impl)",re.I)

def strval(tokstr):
    try:
        import ast; v=ast.literal_eval(tokstr)
        return v if isinstance(v,str) else str(v)
    except Exception:
        return re.sub(r"^[rbuRBUfF]*('''|\"\"\"|'|\")|('''|\"\"\"|'|\")$","",tokstr)

PATHRE=re.compile(r"^[\w./-]+\.[A-Za-z0-9]{1,6}$")
def py_analyze(src):
    """returns dict with writes(bool), pairs, newlit, scaffold, comments, files"""
    r=dict(writes=False,pairs=[],newlit=0,newtext='',scaffold=0,comments=0,files=[],strchars=0,asserts=0,ok=True)
    r['writes']=bool(re.search(r"\.write\(|write_text\(|\.save\(|json\.dump\(|to_csv\(|to_excel\(|open\([^)]*['\"][wa]b?\+?['\"]|writerow|shutil\.(copy|move)",src))
    try:
        toks=list(tokenize.generate_tokens(io.StringIO(src).readline))
    except Exception:
        r['ok']=False; toks=None
    if toks is None:
        lits=[m.group(0) for m in re.finditer(r"'''[\s\S]*?'''|\"\"\"[\s\S]*?\"\"\"|'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"",src)]
        strs=[(None,l) for l in lits]
    else:
        strs=[]
        for k,t in enumerate(toks):
            if t.type==tokenize.COMMENT: r['comments']+=len(t.string)
            if t.type==tokenize.STRING: strs.append((k,t.string))
            # f-strings in 3.12+ are FSTRING_START..END
        # merge fstrings
        if hasattr(tokenize,'FSTRING_START'):
            k=0; cur=None
            for t in toks:
                if t.type==tokenize.FSTRING_START: cur=[t.start,None]
                elif t.type==tokenize.FSTRING_END and cur:
                    cur[1]=t.end; lines=src.split('\n')
                    (l1,c1),(l2,c2)=cur
                    if l1==l2: s=lines[l1-1][c1:c2]
                    else: s='\n'.join([lines[l1-1][c1:]]+lines[l1:l2-1]+[lines[l2-1][:c2]])
                    strs.append((None,s)); cur=None
    r['asserts']=len(re.findall(r"\bassert\b",src))
    used=set(); lit={i:s for i,(k,s) in enumerate(strs)}
    # replace pairs: .replace(STR, STR / re.sub(STR,STR
    if toks:
        idx={k:i for i,(k,s) in enumerate(strs) if k is not None}
        names={}
        for k,t in enumerate(toks):
            # assignment NAME = STRING
            if t.type==tokenize.STRING and k>=2 and toks[k-1].string=='=' and toks[k-2].type==tokenize.NAME:
                names[toks[k-2].string]=k
        for k,t in enumerate(toks):
            if t.type==tokenize.NAME and t.string in('replace','sub') and k+1<len(toks) and toks[k+1].string=='(':
                # args
                args=[];depth=0;j=k+2;cur=[]
                while j<len(toks):
                    s=toks[j].string
                    if s in '([{': depth+=1
                    if s in ')]}':
                        if depth==0: args.append(cur);break
                        depth-=1
                    if s==',' and depth==0: args.append(cur);cur=[]
                    else: cur.append(j)
                    j+=1
                if len(args)>=2:
                    def resolve(a):
                        a=[x for x in a if toks[x].type not in (tokenize.NL,tokenize.NEWLINE)]
                        if len(a)==1 and toks[a[0]].type==tokenize.STRING: return a[0]
                        if len(a)==1 and toks[a[0]].type==tokenize.NAME and toks[a[0]].string in names: return names[toks[a[0]].string]
                        return None
                    ia,ib=resolve(args[0]),resolve(args[1])
                    if t.string=='sub' and len(args)>=3: pass
                    if ia is not None and ib is not None and ia not in used and ib not in used:
                        r['pairs'].append((strval(toks[ia].string),strval(toks[ib].string))); used|={ia,ib}
        # tuples (STR, STR) inside lists -> pairs ; also old/new named
        for k,t in enumerate(toks):
            if t.type==tokenize.STRING and k not in used and k>=1 and toks[k-1].string=='(' :
                j=k+1
                while j<len(toks) and toks[j].type in(tokenize.NL,): j+=1
                if j<len(toks) and toks[j].string==',':
                    j2=j+1
                    while j2<len(toks) and toks[j2].type==tokenize.NL: j2+=1
                    if j2<len(toks) and toks[j2].type==tokenize.STRING and j2 not in used:
                        r['pairs'].append((strval(t.string),strval(toks[j2].string))); used|={k,j2}
        # named old/new
        olds=[(n,k) for n,k in names.items() if k not in used and OLDN.search(n)]
        news=[(n,k) for n,k in names.items() if k not in used and not OLDN.search(n) and NEWN.search(n)]
        if olds and news and len(olds)<=len(news):
            for (n1,k1),(n2,k2) in zip(sorted(olds,key=lambda x:x[1]),sorted(news,key=lambda x:x[1])):
                r['pairs'].append((strval(toks[k1].string),strval(toks[k2].string))); used|={k1,k2}
        for k,t in enumerate(toks):
            if t.type==tokenize.STRING and k not in used:
                v=strval(t.string)
                if PATHRE.match(v) or '/' in v and ' ' not in v and len(v)<200 and re.search(r'\.\w+$',v): r['files'].append(v)
                if len(v)>=60 or '\n' in v: r['newlit']+=len(t.string); r['newtext']+=v+'\n'
                used.add(k)
    else:
        for _,s in strs:
            v=strval(s)
            if len(v)>=60 or '\n' in v: r['newlit']+=len(s); r['newtext']+=v+'\n'
    allstr=sum(len(s) for _,s in strs)
    r['strchars']=allstr
    pairchars=sum(len(a)+len(b) for a,b in r['pairs'])
    r['scaffold']=max(0,len(src)-allstr-r['comments'])+max(0,allstr-r['newlit']-pairchars-0)  # code + short strings + quote overhead
    return r

# ---------- JS (codemode) ----------
def js_literals(src):
    """yield (start,end,kind,raw) for string literals; skip comments; return comments chars"""
    i=0;n=len(src);out=[];com=0
    while i<n:
        c=src[i]
        if c=='/' and i+1<n and src[i+1]=='/':
            j=src.find('\n',i); j=n if j<0 else j; com+=j-i; i=j; continue
        if c=='/' and i+1<n and src[i+1]=='*':
            j=src.find('*/',i+2); j=n if j<0 else j+2; com+=j-i; i=j; continue
        if c in '\'"`':
            j=i+1; depth=0
            while j<n:
                if src[j]=='\\': j+=2; continue
                if c=='`' and src[j]=='$' and j+1<n and src[j+1]=='{':
                    # skip ${...}
                    d=1;j+=2
                    while j<n and d:
                        if src[j]=='{': d+=1
                        elif src[j]=='}': d-=1
                        j+=1
                    continue
                if src[j]==c: break
                if c!='`' and src[j]=='\n': break
                j+=1
            out.append((i,j+1,c,src[i:j+1])); i=j+1; continue
        i+=1
    return out,com

def js_unescape(raw):
    body=raw[1:-1]
    return re.sub(r"\\(.)",lambda m:{'n':'\n','t':'\t'}.get(m.group(1),m.group(1)),body)

def js_analyze(src):
    lits,com=js_literals(src)
    ops=[]; used=set()
    keyed=[]
    for k,(a,b,kind,raw) in enumerate(lits):
        pre=src[max(0,a-40):a]
        m=re.search(r"(\w+)\s*:\s*$",pre)
        keyed.append(m.group(1) if m else None)
    # tool calls
    calls=[(m.start(),m.group(1)) for m in re.finditer(r"tools\.(\w+)\s*\(",src)]
    fscalls=[(m.start(),m.group(0)) for m in re.finditer(r"(fs\.)?(writeFileSync|appendFileSync|writeFile)\s*\(",src)]
    def owner(pos):
        o=None
        for s,name in calls:
            if s<pos: o=(s,name)
        return o
    pending_old=None
    for k,(a,b,kind,raw) in enumerate(lits):
        key=keyed[k]; o=owner(a); v=js_unescape(raw)
        if key=='oldText': pending_old=(k,v); continue
        if key=='newText' and pending_old:
            ops.append(dict(method='cm-edit',pair=(pending_old[1],v),raw=len(raw)+len(lits[pending_old[0]][3]))); used|={k,pending_old[0]}; pending_old=None; continue
        if key=='content' and o and o[1]=='write':
            ops.append(dict(method='cm-write',new=v,raw=len(raw))); used.add(k); continue
        if key=='command' and o and o[1]=='bash':
            ops.append(dict(method='cm-bash',cmd=v,raw=len(raw))); used.add(k); continue
    # fs writes with literal content
    for s,name in fscalls:
        for k,(a,b,kind,raw) in enumerate(lits):
            if a>s and k not in used and (len(raw)>=60 or '\n' in raw):
                ops.append(dict(method='cm-fs',new=js_unescape(raw),raw=len(raw))); used.add(k); break
    # .replace(lit,lit) in JS
    for m in re.finditer(r"\.replace(All)?\s*\(",src):
        nxt=[(k,l) for k,l in enumerate(lits) if l[0]>m.end()-1][:2]
        if len(nxt)==2 and nxt[0][0] not in used and nxt[1][0] not in used and src[m.end():nxt[0][1][0]].strip()=='' :
            ops.append(dict(method='cm-jsreplace',pair=(js_unescape(nxt[0][1][3]),js_unescape(nxt[1][1][3])),raw=len(nxt[0][1][3])+len(nxt[1][1][3]))); used|={nxt[0][0],nxt[1][0]}
    litchars=sum(len(l[3]) for l in lits)
    return ops,com,litchars,lits,used

# ---------- bash ----------
SEDI=re.compile(r"(?:^|[\s;&|(])(sed\s+(?:-[a-zE]*i[a-zE]*\S*|--in-place\S*|-[a-zE]+\s+-i\S*)\s+[\s\S]*?)(?=&&|\|\||;\s|\n|$)")
PERLI=re.compile(r"(?:^|[\s;&|(])(perl\s+-[\w]*i[\w.]*\s[\s\S]*?)(?=&&|\|\||;\s|\n|$)")
def bash_analyze(cmd):
    ops=[]; hds,skel=heredocs(cmd)
    for header,body,d in hds:
        h=header
        hl=len(header)
        if re.search(r"\bgit\s+apply\b|\bpatch\b\s+-p",h):
            plus=sum(len(l)-1 for l in body.split('\n') if l.startswith('+') and not l.startswith('+++'))
            minus=sum(len(l)-1 for l in body.split('\n') if l.startswith('-') and not l.startswith('---'))
            ctx=sum(len(l) for l in body.split('\n') if l.startswith(' '))
            ops.append(dict(method='sh-patch',new_ess=plus,deleted=minus,restated_old=ctx,scaffold=len(body)-plus-minus-ctx,body=len(body),file=None)); continue
        m=re.search(r"\b(python3?|python3\.\d+)\b(?!\s+[\w/.-]+\.py)",h)
        if m and not re.search(r"\bcat\b|\btee\b",h.split('python')[0][-30:] if False else ''):
            ops.append(dict(method='sh-py',src=body,body=len(body))); continue
        if re.search(r"\bnode\b",h) and not re.search(r"\bcat\b",h):
            ops.append(dict(method='sh-node',src=body,body=len(body))); continue
        mt=re.search(r"\b(cat|tee)\b[^|;&]*?(>>?|tee\s+(?:-a\s+)?)\s*(\"[^\"]+\"|'[^']+'|[^\s'\";&|]+)",h)
        if mt or re.search(r">\s*\S+",h):
            f=mt.group(3) if mt else re.search(r">>?\s*['\"]?([^\s'\";&|]+)",h).group(1)
            app='>>' in h or ' -a ' in h
            ops.append(dict(method='sh-append' if app else 'sh-heredoc',new=body,file=f,body=len(body))); continue
        ops.append(dict(method='sh-heredoc-other',body=len(body),header=h[:80]))
    # python -c
    for m in re.finditer(r"\bpython3?\s+-c\s+(['\"])",skel):
        q=m.group(1); j=m.end(); k=j
        while k<len(skel):
            if skel[k]=='\\' and q=='"': k+=2; continue
            if skel[k]==q: break
            k+=1
        src=skel[j:k]
        if q=='"': src=re.sub(r'\\(["\\$`])',r'\1',src)
        ops.append(dict(method='sh-py-c',src=src,body=k-j))
    for m in SEDI.finditer(skel):
        s=m.group(1); ops.append(dict(method='sh-sed',body=len(s),text=s))
    for m in PERLI.finditer(skel):
        s=m.group(1); ops.append(dict(method='sh-perl',body=len(s),text=s))
    for m in re.finditer(r"(?:^|[;&|\n(]\s*)(echo|printf)\b([^;&|\n]*?)(?<![0-9&])(>>?)\s*([^\s;&|>]+)",skel):
        f=m.group(4)
        if f.startswith('/dev/') or f.startswith('&'): continue
        ops.append(dict(method='sh-echo',body=len(m.group(0)),file=f,new=m.group(2)))
    return ops,skel,hds


def js_analyze(src):
    lits,com=js_literals(src)
    bystart={l[0]:k for k,l in enumerate(lits)}
    var={}
    for m in re.finditer(r"(?:const|let|var)\s+(\w+)\s*=\s*",src):
        k=bystart.get(m.end())
        if k is not None: var[m.group(1)]=k
    # also reassign NAME = literal / NAME += literal
    calls=[(m.start(),m.group(1)) for m in re.finditer(r"tools\.(\w+)\s*\(",src)]
    def owner(pos):
        o=None
        for s,name in calls:
            if s<pos: o=(s,name)
        return o
    ops=[];used=set();pending_old=None
    for m in re.finditer(r"\b(oldText|newText|content|command)\b(\s*:\s*)?",src):
        key=m.group(1); o=owner(m.start())
        if any(l[0]<m.start()<l[1] for l in lits): continue
        if m.group(2):
            k=bystart.get(m.end())
            if k is None:
                mi=re.match(r"(\w+)",src[m.end():])
                k=var.get(mi.group(1)) if mi else None
        else:
            # shorthand {path, content}
            if not re.match(r"\s*[,}]",src[m.end():]): continue
            k=var.get(key)
        if key=='oldText':
            pending_old=k; continue
        if key=='newText':
            if pending_old is not None and k is not None:
                ops.append(dict(method='cm-edit',pos=m.start(),pair=(js_unescape(lits[pending_old][3]),js_unescape(lits[k][3])),raw=len(lits[k][3])+len(lits[pending_old][3]))); used|={k,pending_old}
            elif pending_old is not None or k is not None:
                ops.append(dict(method='cm-edit-dyn',raw=0))
            pending_old=None; continue
        if key=='content' and o and o[1]=='write':
            if k is not None: ops.append(dict(method='cm-write',pos=m.start(),new=js_unescape(lits[k][3]),raw=len(lits[k][3]))); used.add(k)
            else: ops.append(dict(method='cm-write-dyn',raw=0))
            continue
        if key=='command' and o and o[1]=='bash' and k is not None:
            ops.append(dict(method='cm-bash',cmd=js_unescape(lits[k][3]),raw=len(lits[k][3]))); used.add(k)
    for m in re.finditer(r"(?:fs\.)?(?:writeFileSync|appendFileSync|writeFile)\s*\(",src):
        for k,(a,b,kind,raw) in enumerate(lits):
            if a>m.end() and k not in used and (len(raw)>=60 or '\n' in raw):
                ops.append(dict(method='cm-fs',new=js_unescape(raw),raw=len(raw))); used.add(k); break
    for m in re.finditer(r"\.replace(?:All)?\s*\(\s*",src):
        k1=bystart.get(m.end())
        rx=None
        if k1 is None:
            mr=re.match(r"/((?:\.|[^/\n])+)/[gimsuy]*\s*,\s*",src[m.end():])
            if mr:
                k2=bystart.get(m.end()+mr.end())
                if k2 is not None and k2 not in used:
                    ops.append(dict(method='cm-jsreplace',pair=(mr.group(1),js_unescape(lits[k2][3])),raw=len(mr.group(1))+len(lits[k2][3]))); used.add(k2)
            continue
        mm=re.match(r"\s*,\s*",src[lits[k1][1]:])
        if mm:
            k2=bystart.get(lits[k1][1]+mm.end())
            if k2 is not None and k1 not in used and k2 not in used:
                ops.append(dict(method='cm-jsreplace',pair=(js_unescape(lits[k1][3]),js_unescape(lits[k2][3])),raw=len(lits[k1][3])+len(lits[k2][3]))); used|={k1,k2}
    litchars=sum(len(l[3]) for l in lits)
    return ops,com,litchars,lits,used

def py_targets(src):
    vars_={m.group(1):m.group(3) for m in re.finditer(r"\b(\w+)\s*=\s*(?:Path\()?\s*(['\"])([^'\"\n]+)\2",src)}
    t=[]
    for m in re.finditer(r"open\(\s*(?:(['\"])([^'\"\n]+)\1|([\w.\[\]'\"]+?))\s*,\s*(?:mode\s*=\s*)?['\"]([wa])",src):
        t.append(m.group(2) if m.group(2) else vars_.get(m.group(3),m.group(3)))
    for m in re.finditer(r"(?:Path\(\s*(['\"])([^'\"\n]+)\1\s*\)|(\w+))\.write_text\(",src):
        t.append(m.group(2) if m.group(2) else vars_.get(m.group(3),m.group(3)))
    for m in re.finditer(r"\.save\(\s*(?:(['\"])([^'\"\n]+)\1|(\w+))",src):
        t.append(m.group(2) if m.group(2) else vars_.get(m.group(3),m.group(3)))
    return t

import difflib as _dl
_pair0=pair
def pair(old,new):
    d=_pair0(old,new)
    a=old.split('\n'); b=new.split('\n')
    sm=_dl.SequenceMatcher(None,a,b,autojunk=False); ins=dele=same=0; hunks=0
    for tag,i1,i2,j1,j2 in sm.get_opcodes():
        if tag=='equal': same+=sum(len(x)+1 for x in b[j1:j2])
        else:
            hunks+=1; ins+=sum(len(x)+1 for x in b[j1:j2]); dele+=sum(len(x)+1 for x in a[i1:i2])
    d.update(l_ess=ins,l_del=dele,l_same=same,hunks=hunks)
    return d
