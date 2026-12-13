"""Extract file views (file, start, end) and grep hits (file, line) from a call."""
import re,json,sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from cls import segments, head_argv, js_strings_bash
def fkey(p):
    p=p.strip().strip('"\'')
    parts=[x for x in p.split('/') if x and x!='.']
    return '/'.join(parts[-2:]) if parts else p
def bname(p): return p.strip().rstrip('/').split('/')[-1]
SEDR=re.compile(r'^(\d+)(?:,(\d+|\$))?p$')
def shell_views(cmd):
    views=[];greps=[]
    pipes,_=segments(cmd)
    for st in pipes:
        a=head_argv(st[0]['argv'])
        if not a: continue
        w=a[0]; args=a[1:]
        nxt=[head_argv(s['argv']) for s in st[1:]]
        if w in('sed',) and ('-n' in args):
            files=[x for x in args if not x.startswith('-') and not re.match(r'^[\d,$p;{} ]+$',x) and not x.startswith('/^') ]
            scripts=[x for x in args if re.match(r'^[\d,$p; ]+$',x)]
            for s in scripts:
                for part in s.split(';'):
                    m=SEDR.match(part.strip())
                    if m and files:
                        s0=int(m.group(1)); e=int(m.group(2)) if m.group(2) and m.group(2)!='$' else (s0 if not m.group(2) else None)
                        views.append((files[-1],s0,e))
        elif w in ('cat','nl','bat') :
            files=[x for x in args if not x.startswith('-') and not x.startswith('<')]
            rng=(1,None)
            if nxt and nxt[0] and nxt[0][0] in ('head','sed'):
                n=nxt[0]; m=None
                if n[0]=='head':
                    for x in n[1:]:
                        mm=re.match(r'^-?(\d+)$',x)
                        if mm: rng=(1,int(mm.group(1)))
                    if rng==(1,None): rng=(1,10)
                else:
                    for x in n[1:]:
                        mm=SEDR.match(x)
                        if mm: rng=(int(mm.group(1)),int(mm.group(2)) if mm.group(2) and mm.group(2)!='$' else None)
            for f in files: views.append((f,)+rng)
        elif w=='head':
            files=[x for x in args if not x.startswith('-') and not re.match(r'^\d+$',x)]
            n=10
            for j,x in enumerate(args):
                mm=re.match(r'^-n?(\d+)$',x)
                if mm: n=int(mm.group(1))
                if x=='-n' and j+1<len(args) and args[j+1].isdigit(): n=int(args[j+1])
            if '-c' in args: n=None
            for f in files: views.append((f,1,n))
        elif w=='tail':
            files=[x for x in args if not x.startswith('-') and not x.startswith('+') and not re.match(r'^\d+$',x)]
            st0=None
            for j,x in enumerate(args):
                if x.startswith('+') and x[1:].isdigit(): st0=int(x[1:])
                if x=='-n' and j+1<len(args) and args[j+1].startswith('+'): st0=int(args[j+1][1:])
            for f in files: views.append((f,st0 if st0 else -1,None))
        elif w=='awk':
            prog=' '.join(args); m=re.search(r'NR\s*>=?\s*(\d+)\s*&&\s*NR\s*<=?\s*(\d+)',prog)
            files=[x for x in args if not x.startswith('-') and x!=args[0]] if args else []
            if m and files: views.append((files[-1],int(m.group(1)),int(m.group(2))))
        if w in ('grep','egrep','rg','ag') or (w=='git' and args[:1]==['grep']):
            files=[x for x in args if not x.startswith('-')]
            greps.append(files[1:] if len(files)>1 else [])
    return views,greps
def call_views(tool,cmd,aj):
    if tool=='read':
        try: a=json.loads(aj)
        except Exception: a={}
        off=a.get('offset',1) or 1; lim=a.get('limit')
        return [(a.get('path',''),off,off+lim-1 if lim else None)],[]
    if tool=='codemode':
        V=[];G=[]
        for c in js_strings_bash(cmd):
            v,g=shell_views(c); V+=v; G+=g
        for m in re.finditer(r'tools\.read\(\s*\{([^}]*)\}',cmd):
            body=m.group(1); p=re.search(r'path\s*:\s*["\'`]([^"\'`]+)',body)
            o=re.search(r'offset\s*:\s*(\d+)',body); l=re.search(r'limit\s*:\s*(\d+)',body)
            if p:
                s0=int(o.group(1)) if o else 1
                V.append((p.group(1),s0,s0+int(l.group(1))-1 if l else None))
        return V,G
    if tool.startswith('bash'): return shell_views(cmd)
    return [],[]
HIT=re.compile(r'^(?:([^\s:]+?):)?(\d+)([:-])')
def grep_hits(res,greps):
    """(file or None, line, is_match)"""
    single=None
    for g in greps:
        if len(g)==1 and '.' in bname(g[0]): single=g[0]
    out=[]
    for l in (res or '').split('\n'):
        m=HIT.match(l)
        if m:
            f=m.group(1) or single
            out.append((f,int(m.group(2)),m.group(3)==':'))
    return out
