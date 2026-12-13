"""Per cut event in the candidate arm (coding, E1): follow-up calls in the next two turns, classified.
refetch = a read command that names a file the cut command named or whose header the cut showed, or a dump that shows
files the cut hid under a directory the cut globbed. log = opens the saved file. Output: events.json."""
import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
from common import *
c=db()
WRITE=re.compile(r'>\s*/app/output|cat\s*>\s*\S|open\([^)]*[\'"]w|write_text|\.write\(|s\.replace\(|sed -i|apply_patch|git apply|tee ')
TEST=re.compile(r'\b(pytest|mvn|gradle|cargo (test|build|check)|go test|npm test|npx (jest|vitest|tsc)|tsc\b|jest|vitest)')
HDR=re.compile(r'^(?:={2,}|#{2,}|-{2,}|\*{3,})\s*(?:\[bin\]\s*)?(\S[^=#\n]*?)\s*(?:={2,}|#{2,}|-{2,}|<==)?\s*$',re.M)
READV=re.compile(r'\b(sed|cat|head|tail|nl|awk|grep|pdftotext|unzip|python3?|strings|less|cut|tr)\b')
def norm(l): return re.sub(r'\s+',' ',l).strip()
def base(p): return p.strip().strip('"\'').rstrip(':').split('/')[-1]
def hdrs(res): return set(base(m.group(1)) for m in HDR.finditer(res or '') if len(m.group(1))>=4)
def fileset(cmd): return set(base(f) for f in re.findall(r'[\w./@+-]*\w\.[A-Za-z]{1,6}\b',cmd or '') if 'pi-bash' not in f)
def globdirs(cmd):
    g=set(m.group(1).split('/')[-1].strip('"') for m in re.finditer(r'([\w.@+-]+|"[^"]+")/[^\s;|]*\*',cmd or ''))
    g|=set(m.group(1) for m in re.finditer(r'"([^"/]+)"/',cmd or ''))
    g|=set(m.group(1) for m in re.finditer(r'for \w+ in ([\w ]+); do',cmd or '') for _ in [0])  # dir lists
    out=set()
    for x in g: out|=set(x.split()) if ' ' in x and not x.startswith('"') else {x}
    return out
def is_refetch(cmd0,res0,cm,r):
    if not READV.search(cm): return False
    if (fileset(cmd0)|hdrs(res0)) & fileset(cm): return True
    gl0=set(re.findall(r'(?<![\w/])\*\.\w+|\w+/\*',cmd0)); gl1=set(re.findall(r'(?<![\w/])\*\.\w+|\w+/\*',cm))
    if gl0 & gl1: return True
    if set(re.findall(r'/tmp/[\w./-]+',cmd0)) & set(re.findall(r'/tmp/[\w./-]+',cm)): return True
    g0=globdirs(cmd0)
    if g0:
        h1=hdrs(r)-hdrs(res0)
        g1=globdirs(cm)|set(x.strip('"') for x in re.findall(r'("[^"]+"|[\w@-]+)/',cm))
        if (g0 & g1) and h1: return True
    return False
# hand labels (checked by eye): follow-ups the detector missed that re-fetch what the cut hid (same PDFs/emails/derived /tmp text)
OVR={(52,3,0,5,0),(138,1,1,2,0),(304,3,0,5,0),(304,5,0,7,0),(304,7,0,8,0),(390,4,0,5,0),(390,4,0,6,0),(473,5,0,6,0),(473,5,0,7,0),
     (473,6,0,7,0),(473,6,0,8,0),(473,7,0,8,0),(464,1,0,3,0),(277,1,1,2,0),(453,1,0,2,0),(365,2,0,3,0),(221,5,0,7,0)}
cuts=json.load(open('cuts.json'))
out=[]
for e in cuts:
    run=e['run']
    T={idx:dict(c_read=cr,c_output=co,c_write=cw,n=n) for idx,cr,co,cw,n in c.execute("select idx,c_read,c_output,c_write,n_calls from turns where run=?",(run,))}
    calls=c.execute("select turn,idx,cmd,result,arg_chars from calls where run=? order by turn,idx",(run,)).fetchall()
    res0=[r for t,i,cm,r,a in calls if t==e['turn'] and i==e['idx']][0]
    head,_,tail=res0.partition('\n[... ')
    tail=tail.split('\n',1)[1] if '\n' in tail else ''
    shown_lines=(head+'\n'+tail).split('\n')
    bpl=sum(len(l.encode())+1 for l in shown_lines)/max(len(shown_lines),1)
    shownset=set(norm(l) for l in shown_lines if len(norm(l))>=12)
    logbase=e['log'].strip().split('/')[-1]
    fol=[]
    for t,i,cm,r,a in calls:
        if t<=e['turn'] or t>e['turn']+2: continue
        cm=cm or ''; r=r or ''
        if logbase in cm or 'pi-bash-' in cm: kind='log'
        elif WRITE.search(cm) or TEST.search(cm): kind='write/test'
        elif is_refetch(e['cmd'],res0,cm,r): kind='refetch'
        else: kind='other'
        if (run,e['turn'],e['idx'],t,i) in OVR: kind='refetch'
        ls=[norm(l) for l in r.split('\n') if len(norm(l))>=12]
        rep=sum(len(l)+1 for l in ls if l in shownset)
        fol.append(dict(turn=t,idx=i,kind=kind,rc=len(r),rep=rep,arg=a or 0,cmd=cm[:160]))
    for f in fol:
        same=[g for g in fol if g['turn']==f['turn']]
        f['turn_all']=all(g['kind'] in ('log','refetch') for g in same) and T[f['turn']]['n']==len(same)
    e2=dict(e); e2.pop('nxt'); e2.pop('head')
    e2.update(bpl=bpl,om_bytes=e['omitted']*bpl,shown_lines=len(shown_lines),fol=fol,turns={k:T[k] for k in (e['turn']+1,e['turn']+2) if k in T})
    out.append(e2)
json.dump(out,open('events.json','w'),indent=0)
agg=collections.defaultdict(collections.Counter)
for e in out:
    k=(e['model'],e['source'])
    first=[f for f in e['fol'] if f['turn']==e['turn']+1]
    kinds=set(f['kind'] for f in first)
    a='log' if 'log' in kinds else 'refetch' if 'refetch' in kinds else 'none' if not first else 'other'
    agg[k][a]+=1; agg[k+(e['cls'],)][a]+=1
for k in sorted(agg): print(k,dict(agg[k]))
