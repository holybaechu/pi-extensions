# Count spreadsheet-id guesses per hr-5058 run. Mode: single (one id per call), list (loop over literal list), product (generated combos).
import sys
TASK,TARGET=sys.argv[1],sys.argv[2]
import sqlite3,re,json,itertools,shlex
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
def js_arr(code,name):
    m=re.search(r'\b'+name+r'\s*=\s*\[(.*?)\]',code,re.S)
    return re.findall(r'"([^"]*)"|\'([^\']*)\'',m.group(1)) if m else None
def flat(l): return [a or b for a,b in l]
SP=r'(?:--spreadsheet_id|--spreadsheet|--id)'
def bash_guesses(cmd):
    g=[];mode=set()
    # nested product loop with s="${p}_${m}${suf}"
    loops=re.findall(r'for (\w+) in (.*?); do',cmd)
    lv={}
    for v,lst in loops:
        try: lv[v]=shlex.split(lst)
        except ValueError: lv[v]=lst.split()
    m=re.search(r's="(\$\{?\w+\}?[^"]*)"',cmd)
    if m and len(loops)>1:
        tpl=m.group(1); vars_=re.findall(r'\$\{?(\w+)\}?',tpl)
        for combo in itertools.product(*[lv[v] for v in vars_]):
            s=tpl
            for v,val in zip(vars_,combo): s=re.sub(r'\$\{?'+v+r'\}?',val,s,count=1)
            g.append(s)
        mode.add('product');return g,mode
    for v,items in lv.items():
        if re.search(SP+r'[ =]"?\$\{?'+v+r'\b',cmd) or re.search(r'\bs="?\$\{?'+v,cmd) and v!='s':
            g+=items;mode.add('list')
    for x in re.findall(SP+r'[ =]("[^"$]*"|\'[^\']*\'|[^\s$"\'|;]+)',cmd):
        g.append(x.strip('"\''));mode.add('single')
    return g,mode
def cm_guesses(code):
    g=[];mode=set()
    pre=js_arr(code,'pre');base=js_arr(code,'bases') or js_arr(code,'base');suf=js_arr(code,'suf')
    if base and suf:
        pre=flat(pre) if pre else ['']
        g=[p+b+s for p in pre for b in flat(base) for s in flat(suf)];mode.add('product');return g,mode
    for name in ('ids','tries'):
        a=js_arr(code,name)
        if a and 'spreadsheet' in code: g+=flat(a);mode.add('list')
    # for (const id of [...]) patterns
    for arr in re.findall(r'for\s*\(const (?:id|s|args|a) of \[(.*?)\]\)',code,re.S):
        if 'spreadsheet' in code: g+=[x for x in flat(re.findall(r'"([^"]*)"|\'([^\']*)\'',arr))];mode.add('list')
    for x in re.findall(r'spreadsheet\s*:\s*"([^"]+)"',code):
        g.append(x);mode.add('single')
    return g,mode
rows=db.execute("select id,model,arm,exp,rep,status,cost,turns from runs where task=? order by model,exp,arm,rep",(TASK,)).fetchall()
out=[]
for rid,model,arm,exp,rep,st,cost,turns in rows:
    E='E2' if exp.endswith('direct') else 'E1'
    allg=[];calls_with=0;modes=set();first=last=found=None;per_turn={}
    for t,i,tool,cmd,args,res in db.execute("select turn,idx,tool,cmd,args_json,result from calls where run=? order by turn,idx",(rid,)):
        if tool=='bash': g,m=bash_guesses(cmd or '')
        elif tool=='codemode': g,m=cm_guesses(cmd or '')
        elif 'google_sheets' in tool:
            a=json.loads(args or '{}'); v=a.get('spreadsheet') or a.get('spreadsheet_id') or a.get('id')
            g,m=([v],{'single'}) if v else ([],set())
        else: g,m=[],set()
        # also ids named in results
        g+= re.findall(r"Spreadsheet with id '([^']*)' not found",res or '')
        g=[x for x in g if x is not None]
        new=[x for x in dict.fromkeys(g) if x not in allg and x not in (TARGET,) ]
        if g:
            calls_with+=1;modes|=m
            if first is None:first=t
            last=t
        if TARGET in g and found is None: found=t
        allg+=new
    rec=dict(id=rid,model=model,E=E,arm=arm,rep=rep,st=st,cost=round(cost,3),turns=turns,n_guess=len(allg),guess_calls=calls_with,modes=sorted(modes),first=first,last=last,found=found,ss_prefixed=[x for x in allg if x.startswith('ss_')][:6])
    out.append(rec)
    print(json.dumps(rec))
json.dump(out,open('guesses_'+TASK+'.json','w'),indent=0)
