import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from lib import *
WRITE=re.compile(r'(send|create|update|add_row|add_to|_add|delete|remove|_post|reply|move|upload|set_)',re.I)
INV=re.compile(r'shellmode\s+(?:--json\s+)?(?:zapier|"?\$\w+"?)\s+(?:--json\s+)?(--list|--help|[a-z_]+)(\s+--help)?')
def tools_in(cmd):
    out=[]
    cmd=cmd or ''
    for v in re.findall(r"""(\w+)=["']?shellmode(?:\s+--json)?\s+zapier""",cmd):
        cmd=re.sub(r'"?\$\{?'+v+r'\}?"?','shellmode zapier',cmd)
    for m in INV.finditer(cmd or ''):
        t=m.group(1)
        if m.group(2): out.append(('help',t))
        elif t=='--list': out.append(('list',None))
        elif t=='--help': out.append(('help',None))
        else: out.append(('write' if WRITE.search(t) else 'read',t))
    return out
ERRL=re.compile(r'^\s*(error:|Usage: shellmode|.*: unknown flag|.*needs a value|.*\{"error":)',re.M)
def err_lines(res): return [l for l in (res or '').split('\n') if ERRL.match(l)]
def err_cause(l):
    if 'Usage: shellmode' in l: return 'help-output'
    if 'unknown flag' in l: return 'unknown-flag'
    if 'needs a value' in l: return 'missing-value'
    if re.search(r"Spreadsheet with id '[^']+' not found",l): return 'guess-spreadsheet-id'
    if re.search(r"Spreadsheet with id '' not found",l): return 'empty-spreadsheet-id'
    if re.search(r"Worksheet '[^']*' not found in spreadsheet ''",l): return 'worksheet-no-spreadsheet'
    if re.search(r"Worksheet '[^']*' not found",l): return 'guess-worksheet'
    if 'SOQL' in l: return 'soql-syntax' if not l.rstrip().endswith(': "') and not l.rstrip().endswith(':') else 'soql-empty-where'
    return 'other:'+l.strip()[:70]
def label(x):
    """primary label of a candidate bash call"""
    ts=tools_in(x['cmd'])
    kinds=set(k for k,_ in ts)
    if not ts: return 'local'
    if kinds=={'list'}: return 'list'
    if kinds<= {'help'}: return 'help'
    if 'list' in kinds and kinds-{'list','help'}: base='list+'
    elif 'help' in kinds: base='help+'
    else: base=''
    el=err_lines(x['result'])
    guess=sum(1 for l in el if err_cause(l).startswith('guess') or err_cause(l) in('empty-spreadsheet-id','worksheet-no-spreadsheet'))
    if guess>=2: return base+'guess-loop'
    if 'write' in kinds and 'read' not in kinds: return base+'write'
    if 'write' in kinds: return base+'read+write'
    return base+'read'
if __name__=='__main__':
    c=con()
    import random; random.seed(1)
    allc=[]
    for r in runs(c,"source='automationbench' and arm='candidate'"):
        for x in calls(c,r['id']): x['lab']=label(x); x['m']=r['model']; allc.append(x)
    print(collections.Counter(x['lab'] for x in allc))
    for lab in sorted(set(x['lab'] for x in allc)):
        s=[x for x in allc if x['lab']==lab]; 
        for x in random.sample(s,min(3,len(s))): print('['+lab+']',x['run'],x['turn'],(x['cmd'] or '')[:220].replace('\n',' '))
