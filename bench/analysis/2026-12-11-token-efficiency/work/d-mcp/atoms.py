import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from seg import *
def split_cells(s):
    out=[];cur='';q=False;depth=0
    for ch in s:
        if ch=='"' : q=not q
        if not q and ch in '[{': depth+=1
        if not q and ch in ']}': depth-=1
        if ch==',' and not q and depth==0: out.append(cur);cur=''
        else: cur+=ch
    out.append(cur); return [x.strip().strip('"') for x in out]
def view_atoms(seg):
    """(path,value,line_index) atoms from a compact view segment"""
    lines=seg.split('\n'); stack=[]; atoms=[]; table=None
    for i,l in enumerate(lines):
        if not l.strip(): continue
        ind=len(l)-len(l.lstrip(' ')); body=l.strip()
        if body.startswith('- '): body=body[2:]; ind+=2
        if table and ind>table[0]:
            for col,v in zip(table[1],split_cells(body)): atoms.append((table[2]+'.'+col,v,i))
            for k,v in table[3]: pass
            continue
        table=None
        while stack and stack[-1][0]>=ind: stack.pop()
        prefix='.'.join(k for _,k in stack)
        m=re.match(r'^("?[^":\[{]+"?(?:\|fromjson)?)(\[\d+\])?(\{([^}]*)\})?( \(every row also has (.*)\))?:( (.*))?$',body)
        if not m: atoms.append((prefix+'.?',body,i)); continue
        key=m.group(1).strip('"'); path=(prefix+'.' if prefix else '')+key
        if m.group(3):
            cols=split_cells(m.group(4)); table=(ind,cols,path,[])
            if m.group(6):
                for kv in split_cells(m.group(6)):
                    if '=' in kv: k,v=kv.split('=',1); atoms.append((path+'.'+k,v,i))
            continue
        if m.group(7) is None:
            stack.append((ind,key)); continue
        val=m.group(8)
        if m.group(2):
            for v in split_cells(val): atoms.append((path,v,i))
        else: atoms.append((path,val.strip('"') if val.startswith('"') and val.endswith('"') else val,i))
    return atoms
def json_atoms(obj,path=''):
    out=[]
    if isinstance(obj,dict):
        for k,v in obj.items(): out+=json_atoms(v,(path+'.' if path else '')+k)
    elif isinstance(obj,list):
        if not obj: out.append((path,'[]',0))
        for v in obj: out+=json_atoms(v,path)
    else:
        out.append((path,'null' if obj is None else ('true' if obj is True else 'false' if obj is False else str(obj)),0))
    return out
def seg_atoms(s):
    if s.startswith('{'):
        try: return json_atoms(json.loads(s.split('\n')[0])),'raw'
        except Exception: return None,'bad'
    return view_atoms(s),'view'
def kind(s,atoms):
    ps=set(p.split('.')[0] for p,_,_ in atoms) if atoms else set()
    if 'message' in ps and any(p.startswith('message.body_plain') for p,_,_ in atoms): return 'gmail_send'
    if 'message' in ps and 'channel' in ps: return 'slack_send'
    if 'event' in ps: return 'cal_create'
    if 'row' in ps: return 'sheets_row_write'
    if 'conversation_id' in ps and 'conversation' in ps: return 'helpscout_update'
    if 'task' in ps: return 'sf_task_create'
    if 'campaign_member' in ps: return 'sf_campaign_add'
    if 'opportunity' in ps: return 'sf_opp_update'
    if atoms and any(p.startswith('results.fields.issuetype') or p=='results.expand' for p,_,_ in atoms): return 'jira_create'
    return None
