import sqlite3, re, sys, collections
try: sys.stdout.reconfigure(encoding='utf-8',errors='replace')
except Exception: pass
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
PR={'opus':dict(o=20e-6,w=5e-6,r=0.2e-6),'sonnet':dict(o=10e-6,w=2.5e-6,r=0.1e-6)}
def db(): return sqlite3.connect(DB,uri=True)
GREPN=re.compile(r'^[^\s]+:\d+[:-]')
def pathline(l):
    s=l.rstrip('\r')
    if not s or s[0] in ' \t' or len(s)>260: return False
    if GREPN.match(s): return False
    if s.startswith('./') or (s.startswith('/') and s.count('/')>=2):
        if ': ' in s or '\t' in s or ' -> ' in s or '  ' in s or s.endswith(':'): return False
        if re.search(r' /\w', s): return False
        return True
    # relative path w/o spaces
    if '/' in s and re.fullmatch(r'[\w.@+~-][\w./@+~,()-]*', s): return True
    return False
def blocks(text, minlen=6):
    L=text.split('\n'); out=[]; i=0
    while i<len(L):
        if pathline(L[i]):
            j=i
            while j<len(L) and pathline(L[j]): j+=1
            if j-i>=minlen: out.append((i,j))
            i=j
        else: i+=1
    return L,out
NUM=re.compile(r'\d+')
def collapse(names):
    """collapse names in one dir that differ only in one numeric field (same width) -> brace set. lossless."""
    used=set(); out={}
    keyd=collections.OrderedDict()
    for k,n in enumerate(names):
        sp=[m.span() for m in NUM.finditer(n)]
        for q,(a,b) in enumerate(sp):
            key=(n[:a], n[b:], b-a if n[a]=='0' else -1)
            keyd.setdefault(key,[]).append((k,n,n[a:b]))
    # greedy: largest groups first
    for key,mem in sorted(keyd.items(), key=lambda kv:-len(kv[1])):
        mem=[m for m in mem if m[1] not in used]
        if len(mem)<3: continue
        vals=sorted(set(m[2] for m in mem), key=lambda v:int(v))
        if len(vals)!=len(mem): continue
        w=len(vals[0]) if key[2]!=-1 else 0
        if w and any(len(v)!=w for v in vals): continue
        if not w and any(v!=str(int(v)) for v in vals): continue
        iv=[int(v) for v in vals]; rng=[]; a=b=iv[0]
        for v in iv[1:]:
            if v==b+1: b=v
            else: rng.append((a,b)); a=b=v
        rng.append((a,b))
        f=lambda v: str(v).zfill(w) if w else str(v)
        items=[]
        for a,b in rng:
            if b-a>=2: items.append('{%s..%s}'%(f(a),f(b)) if len(rng)>1 else '%s..%s'%(f(a),f(b)))
            else: items+= [f(x) for x in range(a,b+1)]
        out[min(m[0] for m in mem)]=key[0]+'{'+','.join(items)+'}'+key[1]
        for m in mem: used.add(m[1])
    res=[]
    for k,n in enumerate(names):
        if k in out: res.append(out[k])
        elif n not in used: res.append(n)
    return res
def render(paths, series):
    g=collections.OrderedDict()
    for p in paths:
        d,sl,b=p.rpartition('/')
        g.setdefault(d,[]).append(b)
    out=[]
    for d,bs in g.items():
        if len(bs)==1: out.append(d+'/'+bs[0]); continue
        out.append(d+'/')
        out.extend('  '+n for n in (collapse(bs) if series else bs))
    return out
def digest(text, series):
    L,bl=blocks(text)
    if not bl: return text, 0, 0, 0
    out=[]; prev=0; np=0; rawc=0
    for i,j in bl:
        out.extend(L[prev:i]); seg=[x.rstrip('\r') for x in L[i:j]]
        r=render(seg,series)
        if len('\n'.join(r))<len('\n'.join(seg)): out.extend(r)
        else: out.extend(seg)
        np+=j-i; rawc+=len('\n'.join(seg)); prev=j
    out.extend(L[prev:])
    return '\n'.join(out), len(bl), np, rawc
