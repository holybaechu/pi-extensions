# Item 6: output-cap cuts and behaviour around them; held-out (50KB stated) vs confirm (true 10KB/256 lines stated).
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
import statistics as st
CUT=re.compile(r'\[\.\.\. (\d+) lines? omitted\. Full output: (/tmp/pi-bash-[0-9a-f]+\.log)\]')
SEG=re.compile(r'\s*(?:&&|\|\||;|\n)\s*')
READV=('cat','head','tail','sed','nl','less','more','awk','strings')
PATHY=re.compile(r"^[\w./~@+-]*[./][\w./~@+-]*$")
def strip_heredocs(cmd):
    return re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n.*?^\s*\1\s*$", '<<HD', cmd, flags=re.S|re.M)
def files_read(cmd):
    """file arguments of read-like commands (first stage of each pipeline only)"""
    out=[]
    for seg in SEG.split(strip_heredocs(cmd)):
        stage=seg.split('|')[0].strip()
        toks=stage.split()
        if not toks: continue
        if toks[0]=='cd': continue
        if toks[0] in READV:
            args=[t.strip("'\"") for t in toks[1:]]
            if toks[0]=='sed': args=[a for a in args if not re.match(r"^-?\d|^-n$|^-e$|^[\d,]+p$|^-E$",a)]
            if toks[0]=='awk': args=args[1:] if args else []
            out+=[a for a in args if not a.startswith('-') and PATHY.match(a) and not re.match(r'^\d+(,\d+)?p?$',a) and a not in ('/dev/null',)]
    return out
def base(p): return p.rstrip('/').rsplit('/',1)[-1]
SB8=('127933','39f287','446234','507c59','78111f','7a1d9e','b6e11d','e75ffc')
for scope in ('all','sb8'):
  for arm in ('candidate','default'):
    for w in ('cf','ho'):
      c=db(w)
      for m,s in CELLS:
        rs=[r for r in cand_runs(c,w,arm) if r[1]==m and r[2]==s]
        if scope=='sb8':
            if s!='shellbench': continue
            rs=[r for r in rs if r[3][:6] in SB8]
        S=collections.Counter(); filesper=[]; rch=[]; samples=[]
        for r in rs:
            calls=c.execute("select turn,idx,tool,cmd,result,result_chars from calls where run=? order by turn,idx",(r[0],)).fetchall()
            S['calls']+=len(calls)
            for k,(turn,idx,tool,cmd,res,rc) in enumerate(calls):
                res=res or ''; cmd=cmd or ''
                if tool!='bash': continue
                S['bash']+=1
                if re.search(r'\|\s*head\b',cmd): S['pipehead']+=1
                if re.search(r'\bfind\b[^|\n]*\|\s*(sort[^|\n]*\|\s*)?head\b',cmd): S['findhead']+=1
                if re.search(r'\bfind\b',cmd): S['find']+=1
                fr=files_read(cmd)
                m_=CUT.search(res)
                if fr:
                    S['readcalls']+=1; filesper.append(len(set(fr))); rch.append(rc)
                    if 8000<=rc<10240 and not m_: S['read8to10']+=1
                    if rc>=10240 and not m_: S['readover10']+=1
                if m_ or (arm=='default' and rc>10240):
                    S['bigout']+=1
                if not m_: continue
                S['cuts']+=1; S['cut_lines']+=int(m_.group(1))
                if len(set(fr))>1: S['cut_multi']+=1
                nxt=calls[k+1:k+3]
                ntext=' '.join((x[3] or '') for x in nxt)
                if m_.group(2) in ntext or 'pi-bash-' in ntext: S['open_log']+=1
                elif fr and any(base(f) in ntext for f in set(fr)): S['reread']+=1
                elif not nxt: S['cut_last']+=1
                else: S['other_next']+=1
                if len(samples)<4: samples.append((r[0],turn,cmd[:90].replace('\n',' '),(nxt[0][3] if nxt else '')[:90].replace('\n',' ')))
        n=len(rs); b=S['bash'] or 1
        print(f"{scope} {arm:9} {w} {m:6} {s:11} runs={n} bash/run={S['bash']/n:.1f} cuts={S['cuts']} ({S['cuts']/n:.2f}/run; multi-file {S['cut_multi']}) next: re-read {S['reread']} open-log {S['open_log']} other {S['other_next']} none {S['cut_last']} | '|head' {100*S['pipehead']/b:.0f}% of bash ({S['pipehead']/n:.1f}/run), find|head {S['findhead']}/{S['find']} finds | read calls {S['readcalls']} files/read mean {st.mean(filesper) if filesper else 0:.2f} median result {st.median(rch) if rch else 0:.0f}ch, uncut 8-10K {S['read8to10']} uncut>10K {S['readover10']}"+(f" outputs>10KB {S['bigout']}" if arm=='default' else ''))
        if arm=='candidate' and scope=='all':
            for x in samples: print('      sample',x)
