# lifetime $ attribution per content kind: prefix(const/project_context/user), output parts, results by kind, per-turn overhead
import sqlite3, collections, re, json, sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':dict(o=20,w=5,r=.2,i=4),'sonnet':dict(o=10,w=2.5,r=.1,i=2)}
TPC={'th':0.9,'tx':0.34,'args':0.39}
TEST=re.compile(r"\b(pytest|go (test|build|vet)|mvn|gradlew?|cargo (test|build|check)|npm (run|test)|npx|pnpm|yarn|jest|vitest|tox|make\b|tsc\b|unittest|javac|dotnet|bun test|ruby -I|rspec|phpunit)")
EDIT=re.compile(r"(sed\s+-i|perl\s+-\w*i|cat\s*>|cat\s*<<|>\s*[\w./-]+\.\w+\s*<<|tee\s|apply_patch|git\s+apply|patch\s+-p|\.write_text|open\([^)]*['\"]w|write_text|\.replace\(|tools\.(edit|write)\()")
SEARCH=re.compile(r"(^|[\s;|&(])(grep|rg|find|ls|tree|fd|git\s+grep|git\s+ls-files)\b")
VIEW=re.compile(r"(^|[\s;|&(])(cat|sed\s+-n|head|tail|nl|less|awk|xxd|od|pdftotext|python3?\b.*(openpyxl|docx|pdfplumber|PyPDF|email|zipfile|xlrd|pandas)|tools\.read)")
GIT=re.compile(r"(^|[\s;|&(])git\s+(diff|status|log|show|stash|checkout|blame)")
def kind(tool,cmd):
    if tool=='read': return 'view'
    if tool in('edit','write'): return 'edit'
    c=cmd or ''
    if 'shellmode' in c or 'tools.mcp__' in c or tool.startswith('mcp__'): return 'mcp'
    if TEST.search(c): return 'test'
    if EDIT.search(c): return 'edit'
    if GIT.search(c): return 'git'
    if SEARCH.search(c) and not VIEW.search(c.split('|')[0] if '|' in c else ''): 
        # first command decides between search and view
        first=re.split(r'&&|;|\n',c.strip())[0]
        if VIEW.search(first) and not SEARCH.search(first): return 'view'
        return 'search'
    if VIEW.search(c): return 'view'
    return 'other'
def run_attr(rid,model):
    pr=P[model]
    T=db.execute("select idx,input,output,cache_read,cache_write,thinking_chars,text_chars,call_chars,c_output,c_read,c_write,cost from turns where run=? order by idx",(rid,)).fetchall()
    n=len(T)
    calls=collections.defaultdict(list)
    for t,tool,cmd,rc in db.execute("select turn,tool,cmd,result_chars from calls where run=?",(rid,)):
        calls[t].append((kind(tool,cmd),rc or 0))
    out=collections.Counter()
    prompt=[t[1]+t[3]+t[4] for t in T]
    # prefix
    sec=dict(db.execute("select section,length(text) from system where run=? and seq<=1",(rid,)).fetchall())
    pc=sec.get('project_context',0); us=sec.get('user',0)
    p0=prompt[0]
    var=0.41*(pc+us); var=min(var,p0)
    shares={'prefix_const':(p0-var)/p0,'prefix_projctx':(pc/(pc+us) if pc+us else 0)*var/p0,'prefix_user':(us/(pc+us) if pc+us else 0)*var/p0}
    c0=T[0][9]+T[0][10]+T[0][1]*pr['i']/1e6
    later=p0*pr['r']/1e6*(n-1)
    for k,s in shares.items(): out[k]+= (c0+later)*s
    for i,(idx,inp,o,cr,cw,th,tx,cc,co,crd,cwr,cost) in enumerate(T):
        # output parts
        e={'think':TPC['th']*th,'text':TPC['tx']*tx,'args':TPC['args']*cc}
        es=sum(e.values()) or 1
        parts={k:o*v/es for k,v in e.items()} if sum(e.values())>0 else {'think':o}
        reads_after=max(0,n-1-(i+1))  # turns i+2..n-1
        for k,v in parts.items():
            out['out_'+k]+=v*pr['o']/1e6
            if i+1<n:
                out['ctx_'+k]+=v*(pr['w']+pr['r']*reads_after)/1e6
        if i+1<n:
            delta=prompt[i+1]-prompt[i]-o
            cl=calls.get(idx,[])
            rc=sum(x[1] for x in cl)
            ovh=min(max(delta,0),100*max(1,len(cl)) if cl else max(delta,0))
            res=max(delta-ovh,0)
            out['ctx_overhead']+=ovh*(pr['w']+pr['r']*reads_after)/1e6
            for kd,c in cl:
                share=c/rc if rc else 1/len(cl)
                out['res_'+kd]+=res*share*(pr['w']+pr['r']*reads_after)/1e6
            if not cl: out['res_none']+=res*(pr['w']+pr['r']*reads_after)/1e6
    return out
if __name__=='__main__':
    agg=collections.defaultdict(collections.Counter); cost=collections.Counter(); nr=collections.Counter()
    for rid,model,arm,src,c in db.execute("select id,model,arm,source,cost from runs where exp like '%stock-pi'").fetchall():
        a=run_attr(rid,model); key=(model,src,arm)
        agg[key].update(a); cost[key]+=c; nr[key]+=1
    keys=sorted(set(k for a in agg.values() for k in a))
    print('model src arm n $/run modelsum% | '+' '.join(keys))
    res={}
    for key in sorted(agg):
        a=agg[key]; tot=cost[key]
        print(key, nr[key], '%.4f'%(tot/nr[key]), '%.1f'%(100*sum(a.values())/tot), ' '.join('%s=%.1f'%(k,100*a[k]/tot) for k in keys if a[k]))
        res['|'.join(key)]={k:a[k]/nr[key] for k in keys}
    json.dump(res,open('D:/Projects/epsilon/.audit/edge3/work/fixed/attrib.json','w'),indent=0)
