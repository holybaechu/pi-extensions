# Python port of src/render.ts renderView (approximate: numbers via json default parsing)
import json,re
NEVER_BARE=re.compile(r'^$|^\s|\s$|[\x00-\x1f\x7f\u2028\u2029]|^["\[{-]|^(?:true|false|null)$|^\d+(?:\.\d+)?(?:[eE][+-]?\d+)?$')
ITEM=re.compile(r': |:$'); CELL=re.compile(r'[,"]'); SHARED=re.compile(r'[,"()]')
STEP='  '
def isobj(v): return isinstance(v,dict)
def iscont(v): return isinstance(v,(dict,list))
def container(text):
    if not re.match(r'^\s*[\[{]',text): return None
    try: v=json.loads(text)
    except Exception: return None
    return v if iscont(v) and len(v)>0 else None
def scalar(v,quoted=None):
    if v is None: return 'null'
    if v is True: return 'true'
    if v is False: return 'false'
    if isinstance(v,(int,float)): return json.dumps(v)
    if NEVER_BARE.search(v) or (quoted and quoted.search(v)): return json.dumps(v,ensure_ascii=False)
    return v
def keytext(k): return k if re.match(r'^[A-Za-z_]\w*$',k) else json.dumps(k,ensure_ascii=False)
def inline(v): return json.dumps(v,separators=(',',':'),ensure_ascii=False)
def cell(v,q): return inline(v) if iscont(v) else scalar(v,q)
def samekeys(items):
    if len(items)<2 or not isobj(items[0]): return False
    ks=list(items[0].keys())
    return len(ks)>0 and all(isobj(i) and list(i.keys())==ks for i in items)
def columns(rows,path):
    out=[]
    for k in rows[0].keys():
        vals=[r[k] for r in rows]
        if samekeys(vals): out+=columns(vals,path+[k])
        else: out.append((path+[k],vals))
    return out
def field(name,value,indent,lines):
    def line(t): lines.append(indent+('' if name=='' else name+': ')+t)
    if isinstance(value,str) and name!='' and not re.search(r'[\r\n]',value):
        held=container(value)
        if held is not None: return field(name+'|fromjson',held,indent,lines)
    if isinstance(value,list): return array(name,value,indent,lines)
    if not isobj(value): return line(scalar(value,ITEM if name=='' else None))
    if len(value)==0: return line('{}')
    if name!='': lines.append(indent+name+':')
    members(value,indent if name=='' else indent+STEP,lines)
def members(o,indent,lines):
    for k,v in o.items(): field(keytext(k),v,indent,lines)
def array(name,items,indent,lines):
    if not items: lines.append(indent+('' if name=='' else name+': ')+'[]'); return
    head=f'{indent}{name}[{len(items)}]'
    if all(not iscont(i) for i in items): lines.append(head+': '+','.join(cell(i,CELL) for i in items)); return
    if samekeys(items): return table(head,items,indent,lines)
    lines.append(head+':')
    for it in items: listitem(it,indent+STEP,lines)
def listitem(it,indent,lines):
    start=len(lines); inner=indent+STEP
    if isobj(it) and len(it)>0: members(it,inner,lines)
    else: field('',it,inner,lines)
    lines[start]=indent+'- '+lines[start][len(inner):]
def table(head,rows,indent,lines):
    al=columns(rows,[])
    varying=[c for c in al if len(set(inline(v) for v in c[1]))>1]
    shown=varying if varying else al[:1]
    shared=[c for c in al if c not in shown]
    named='' if not shared else ' (every row also has '+', '.join('.'.join(map(keytext,p))+'='+cell(v[0],SHARED) for p,v in shared)+')'
    lines.append(head+'{'+','.join('.'.join(map(keytext,p)) for p,_ in shown)+'}'+named+':')
    for i in range(len(rows)): lines.append(indent+STEP+','.join(cell(v[i],CELL) for _,v in shown))
def render(printed):
    v=container(printed)
    if v is None: return None
    lines=[]
    if isinstance(v,list): field('',v,'',lines)
    else: members(v,'',lines)
    view=''.join(l+'\n' for l in lines)
    return view if len(view)<len(printed) else None
