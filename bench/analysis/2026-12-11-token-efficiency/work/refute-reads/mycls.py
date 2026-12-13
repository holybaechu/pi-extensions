import re,json
HD=re.compile(r"<<-?\s*['\"]?([A-Za-z_]\w*)['\"]?")
def strip_hd(cmd):
    out=[];L=cmd.split('\n');i=0;writes_hd=False
    while i<len(L):
        ln=L[i];out.append(ln);i+=1
        for m in HD.finditer(ln):
            t=m.group(1)
            while i<len(L) and L[i].strip()!=t: i+=1
            i+=1
    return '\n'.join(out)
TESTW=re.compile(r'\b(pytest|py\.test|tox|mvn|mvnw|gradlew?|go (test|build|vet|run)|cargo|npm|npx|yarn|pnpm|bun|jest|vitest|make|tsc|javac|node|deno|dotnet|ruby|rspec|php|composer|sbt|python3? (-m \w+|[\w/.-]+\.py|-c))')
def words(seg):
    seg=seg.strip()
    seg=re.sub(r'^(\w+=\S+\s+)+','',seg)
    seg=re.sub(r'^(timeout\s+\S+|sudo|env|time|command)\s+','',seg)
    return seg
def classify(tool,cmd,args):
    if tool=='read': return 'view'
    if tool in('edit','write'): return 'edit'
    if tool!='bash' and tool!='codemode': return 'other'
    if tool=='codemode':
        # crude: look at tools.read / bash command strings
        kinds=set()
        if re.search(r'tools\.(edit|write)\(',cmd): kinds.add('edit')
        if re.search(r'tools\.read\(',cmd): kinds.add('view')
        body=' '.join(re.findall(r'command\s*:\s*[`"\'](.*?)[`"\']\s*[,}]',cmd,re.S))
        if body: kinds|=set([classify('bash',body,None)])
        for p in ['test','edit','view','search','list','git','other']:
            if p in kinds: return p
        return 'other'
    s=strip_hd(cmd)
    hd=bool(HD.search(cmd))
    segs=re.split(r'\|\||&&|;|\n|\|',s)
    ks=set()
    for seg in segs:
        w=words(seg)
        if not w: continue
        f=w.split()[0].split('/')[-1]
        if TESTW.match(w) or f in('pytest','mvn','./mvnw','./gradlew','gradle','cargo','npm','npx','yarn','pnpm','jest','tsc','node','go','make','dotnet','java','javac'):
            ks.add('test'); continue
        if f in ('python','python3'):
            ks.add('py'); continue
        if (hd and f=='cat') or re.search(r'\bsed\s+-i|\bperl\s+-[pi]',w) or re.search(r'>\s*[\w./-]+\s*$',w) and f in('cat','echo','printf') or f in('cp','mv','rm','mkdir','tee','patch','touch'):
            ks.add('edit'); continue
        if f in('cat','nl','sed','head','tail','awk','less','bat') : ks.add('view'); continue
        if f in('grep','rg','egrep','ag','ack'): ks.add('search'); continue
        if f=='git':
            sub=(w.split()+['',''])[1]
            ks.add('search' if sub=='grep' else ('list' if sub=='ls-files' else 'git')); continue
        if f in('find','ls','tree','fd','du','wc'): ks.add('list'); continue
        if f in('pdftotext','unzip','xlsx2csv','pandoc','jq','strings'): ks.add('convert'); continue
        if f in('echo','cd','printf','true','pwd','export','for','do','done','if','then','fi','sort','uniq','xargs','cut','tr','wc'): continue
        ks.add('other')
    for p in ['test','py','edit','view','search','list','convert','git','other']:
        if p in ks: return p
    return 'other'
