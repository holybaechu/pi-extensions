"""Shared: db, prices, proxy tokenizer, listing detection + renderer, repeated-line folder."""
import sqlite3, re, json, collections, sys, math
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
PR={'opus':dict(o=20e-6,w=5e-6,r=0.2e-6),'sonnet':dict(o=10e-6,w=2.5e-6,r=0.1e-6)}
try: sys.stdout.reconfigure(encoding='utf-8',errors='replace')
except Exception: pass
def db(): return sqlite3.connect(DB,uri=True)

# ---- proxy tokenizer (relative measure; calibrated to measured chars/token per source) ----
TOKRE=re.compile(r"[A-Za-z]+|[0-9]{1,3}|[ \t]+|\n|[^\sA-Za-z0-9]")
def ptok(s):
    n=0
    for m in TOKRE.finditer(s):
        t=m.group()
        if t[0].isalpha(): n+= max(1,math.ceil(len(t)/7))
        elif t[0] in ' \t': n+= 1 if len(t)<=1 else 1+ (len(t)-1)//8   # leading spaces merge
        else: n+=1
    return n

CAPRE=re.compile(r'\[\.\.\. \d+ lines? (?:of the view )?omitted\. Full output')

# ---- listing detection ----
EXT=re.compile(r'\.[A-Za-z][A-Za-z0-9]{0,7}$')
def is_path(l):
    s=l.rstrip()
    if not s or len(s)>300 or s!=l.rstrip('\r') and False: return False
    if s[0] in ' \t': return False
    if s.startswith('./') or (s.startswith('/') and len(s)>1):
        if ': ' in s or '\t' in s or ' -> ' in s or '  ' in s or ' /' in s or '[' in s or '<' in s: return False
        if s.startswith('/') and not (s.count('/')>=2 or EXT.search(s)): return False
        if s.startswith('/') and ' ' in s and not EXT.search(s): return False
        return True
    if '/' in s and ' ' not in s and ':' not in s and '=' not in s and not s.startswith(('-','+','#','<','(','*')) and re.match(r'^[\w.@+~-][\w./@+~,()-]*$',s):
        return True
    return False
def is_bare(l):
    s=l.rstrip()
    return bool(s) and len(s)<=160 and s[0] not in ' \t-#*=<>[|' and '/' not in s and ': ' not in s and '\t' not in s and '  ' not in s and EXT.search(s) is not None and len(s.split())<=12

def blocks(text, minlen=6):
    """yield (start,end,kind) of maximal runs of path lines (kind 'p') or bare-name lines (kind 'b')."""
    L=text.split('\n'); i=0; out=[]
    while i<len(L):
        if is_path(L[i]):
            j=i
            while j<len(L) and is_path(L[j]): j+=1
            if j-i>=minlen: out.append((i,j,'p'))
            i=max(j,i+1); continue
        if is_bare(L[i]):
            j=i
            while j<len(L) and is_bare(L[j]): j+=1
            if j-i>=minlen: out.append((i,j,'b'))
            i=max(j,i+1); continue
        i+=1
    return L,out

# ---- series collapse ----
NUM=re.compile(r'\d+')
def collapse(names, minrun=3):
    """names -> list of display strings; numbered series with one varying numeric field -> brace ranges.
    Every name recoverable: gaps are explicit ranges, odd names listed separately."""
    rest=list(names); outd={}  # index of first member -> display
    used=set()
    # candidate keys: for each numeric field position (from last), template with that field wild
    parts={n:NUM.split(n) for n in names}; nums={n:NUM.findall(n) for n in names}
    for pos_from_end in range(0,4):
        groups=collections.OrderedDict()
        for k,n in enumerate(names):
            if n in used: continue
            ns=nums[n]
            if len(ns)<=pos_from_end: continue
            p=len(ns)-1-pos_from_end
            key=(tuple(parts[n]),tuple(x if q!=p else None for q,x in enumerate(ns)),len(ns[p]) if ns[p].startswith('0') and len(ns[p])>1 else 0, p)
            groups.setdefault(key,[]).append((k,n))
        for key,mem in groups.items():
            if len(mem)<minrun: continue
            p=key[3]; pad=key[2]
            vals=sorted(set(int(nums[n][p]) for _,n in mem))
            # all members must render back exactly: zero padding consistent
            ok=all((str(int(nums[n][p])).zfill(pad) if pad else str(int(nums[n][p])))==nums[n][p] for _,n in mem)
            if not ok: continue
            w=pad
            rng=[];a=vals[0];b=a
            for v in vals[1:]:
                if v==b+1: b=v
                else: rng.append((a,b)); a=b=v
            rng.append((a,b))
            f=lambda v: str(v).zfill(w) if w else str(v)
            items=[]
            for a,b in rng:
                if a==b: items.append(f(a))
                elif b==a+1: items+= [f(a),f(b)]
                else: items.append('{'+f(a)+'..'+f(b)+'}' if len(rng)>1 else f(a)+'..'+f(b))
            spec=','.join(items)
            if len(rng)>len(vals)/2:   # gappy: exact sorted set
                items=[f(v) for v in vals]
            pre=''.join(x+(nums[mem[0][1]][q] if q<p else '') for q,x in enumerate(parts[mem[0][1]][:p+1]))
            post=''.join(nums[mem[0][1]][q]+parts[mem[0][1]][q+1] for q in range(p+1,len(nums[mem[0][1]]))) if p+1<len(nums[mem[0][1]]) else ''
            # rebuild pre/post exactly from first member
            n0=mem[0][1]; spans=[m.span() for m in NUM.finditer(n0)]; s0,e0=spans[p]
            pre,post=n0[:s0],n0[e0:]
            br='{'+spec+'}' if ',' in spec or '..' in spec else spec
            outd[mem[0][0]]=f"{pre}{br}{post} ({len(mem)})"
            for _,n in mem: used.add(n)
    out=[]
    for k,n in enumerate(names):
        if k in outd: out.append(outd[k])
        elif n not in used: out.append(n)
    return out

def render_paths(paths, series=True, tree=False):
    groups=collections.OrderedDict()
    for p in paths:
        p=p.rstrip()
        d,sl,b=p.rpartition('/')
        if not sl: d,b='',p
        if b=='' : # directory line "x/"
            d,_,b=d.rpartition('/'); b=b+'/'
        groups.setdefault(d,[]).append(b)
    out=[]
    for d,bs in groups.items():
        names=collapse(bs) if series else bs
        if len(bs)==1 and not tree:
            out.append((d+'/' if d else '')+names[0]); continue
        out.append(f"{d}/ ({len(bs)})" if d else f"({len(bs)})")
        out.extend('  '+n for n in names)
    return '\n'.join(out)

def render_bare(names, series=True):
    return '\n'.join(collapse(names) if series else names)

def digest_listings(text, series=True, minlen=6, mark_complete=False):
    """apply renderer to every listing block in a printed output. returns (new_text, n_blocks, n_paths)."""
    L,bl=blocks(text,minlen)
    if not bl: return text,0,0
    out=[];prev=0;np=0
    for i,j,k in bl:
        out.extend(L[prev:i])
        seg=L[i:j]; np+=len(seg)
        r=render_paths(seg,series) if k=='p' else render_bare(seg,series)
        if mark_complete: r+=f"\n[{len(seg)} paths]"
        # never longer than original
        out.append(r if len(r)<len('\n'.join(seg)) else '\n'.join(seg))
        prev=j
    out.extend(L[prev:])
    return '\n'.join(out),len(bl),np

# ---- repeated-line folding ----
def fold_consecutive(text, minrep=3):
    L=text.split('\n'); out=[]; i=0
    while i<len(L):
        j=i
        while j<len(L) and L[j]==L[i]: j+=1
        if j-i>=minrep and L[i].strip(): out.append(L[i]); out.append(f"[previous line x{j-i}]")
        else: out.extend(L[i:j])
        i=j
    return '\n'.join(out)

def fold_blocks(text, seen, minlines=3, minchars=120, label='above'):
    """replace runs of >=minlines lines whose each line (len>=8) is in `seen` (dict line->tag) with a marker.
    Conservative: only lines >=8 chars count; run total chars >= minchars."""
    L=text.split('\n'); out=[]; i=0
    while i<len(L):
        if len(L[i])>=8 and L[i] in seen:
            j=i
            while j<len(L) and len(L[j])>=8 and L[j] in seen: j+=1
            run=L[i:j]
            if j-i>=minlines and sum(len(x)+1 for x in run)>=minchars:
                out.append(f"[{j-i} lines identical to {seen[L[i]]}]"); i=j; continue
            out.extend(run); i=j; continue
        out.append(L[i]); i+=1
    return '\n'.join(out)

# ---- contiguous block folding (exact: a run of >=minlines lines equal to an earlier contiguous run) ----
class Seen:
    def __init__(self): self.docs=[]; self.idx=collections.defaultdict(list)
    def add(self,lines,tag):
        d=len(self.docs); self.docs.append((lines,tag))
        for p,l in enumerate(lines):
            if len(l.strip())>=4: self.idx[l].append((d,p))
    def longest(self,L,i,limit_doc=None,limit_pos=None):
        best=(0,None,None)
        for d,p in self.idx.get(L[i],())[:200]:
            lines,tag=self.docs[d]; m=0
            while i+m<len(L) and p+m<len(lines) and L[i+m]==lines[p+m] and not (d==limit_doc and p+m>=limit_pos): m+=1
            if m>best[0]: best=(m,tag,p)
        return best
def fold_exact(text, seen, minlines=3, minchars=120, within=True):
    """fold runs equal to an earlier contiguous run, earlier in this output (within) or in an earlier output (seen)."""
    L=text.split('\n'); out=[]; i=0
    cur=Seen()
    if within: cur.add(L,'lines above')
    while i<len(L):
        m1,t1,p1=seen.longest(L,i) if seen else (0,None,None)
        m2,t2,p2=(0,None,None)
        if within:
            # earlier in same output: positions < i
            m2,t2,p2=cur.longest(L,i,limit_doc=0,limit_pos=i)
        m,t,p=(m1,t1,p1) if m1>=m2 else (m2,t2,p2)
        if m>=minlines and sum(len(x)+1 for x in L[i:i+m])>=minchars and sum(1 for x in L[i:i+m] if len(x.strip())>=4)>=minlines:
            out.append(f"[{m} lines identical to {t}{'' if t=='lines above' else ''}]"); i+=m
        else: out.append(L[i]); i+=1
    return '\n'.join(out)
