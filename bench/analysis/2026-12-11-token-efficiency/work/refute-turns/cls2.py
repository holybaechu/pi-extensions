HDR=re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
PYW=re.compile(r"open\([^)]*['\"][wa]b?\+?['\"]|write_text\(|write_bytes\(|\.save\(|to_excel\(|to_csv\(|writeFileSync|shutil\.(copy|move)|os\.(rename|remove|replace)|json\.dump\(|\.writelines?\(")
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
REDIR=re.compile(r"(?<![0-9&<>=-])>>?\s*(?!/dev/|&|/tmp|\s*$)['\"]?[\w./$~{-]")
def bash_kind(cmd):
    head,bodies=split_hd(cmd)
    nq=re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"","''",head)
    w = bool(REDIR.search(nq) or re.search(r"\bsed\s+(-[a-zA-Z]*\s+)*-i|\bperl\s+-[a-z]*i|\bpatch\b|git apply|\btee\s+(-a\s+)?(?!/tmp|/dev)[\w./]|(^|[;&|\s])(cp|mv|rm|touch|mkdir)\s",nq))
    # mkdir alone isn't an edit; refine
    if not w:
        for h,b in bodies:
            if PYW.search(b) or re.search(r"(^|\s)(cat|tee)\b[^|]*>",h): w=True
        if re.search(r"python3?\s+-c",head) and PYW.search(cmd): w=True
    if w and not REDIR.search(nq) and not bodies and re.fullmatch(r"\s*(cd [^;&]+[;&]+\s*)?mkdir[^;&|]*",nq.strip()): w=False
    if w: return 'edit'
    if TEST.search(nq): return 'test'
    if re.search(r"\b(python3?|node)\b",nq): return 'run'
    if re.search(r"(^|[;&|(]\s*)git\s",nq): return 'git'
    return 'look'
def call_kind(cl):
    tool=cl['tool']; cmd=cl['cmd'] or ''
    if tool in ('edit','write'): return 'edit'
    if tool=='read': return 'look'
    if tool=='bash': return bash_kind(cmd)
    if tool=='codemode':
        if re.search(r"tools\.(edit|write)\(",cmd) or PYW.search(cmd): return 'edit'
        inner=[m[1] for m in re.findall(r"command:\s*([`'\"])((?:\\.|(?!\1).)*)\1",cmd,re.S)]
        ks=[bash_kind(x) for x in inner]
        for k in ['edit','test','run','git','look']:
            if k in ks: return k
        if re.search(r"command:\s*\w",cmd):  # command built from variable
            if re.search(r"python",cmd): return 'run'
        return 'look'
    return 'other'
