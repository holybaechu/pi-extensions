import json,collections,re,sys
C=[json.loads(l) for l in open('D:/Projects/epsilon/.audit/edge3/work/edits/calls.jsonl')]
NON=('nowrite','other','-dyn')
def is_edit(c): return any(not o['method'].endswith(NON) for o in c['ops'])
def edit_fail(c):
    r=c['result'] or ''
    if c['tool']=='edit' and c['is_error']: return 'pi-edit-error'
    if c['tool']=='codemode':
        if 'Script failed' in r[:200] or 'Script error' in r[:300]:
            m=re.search(r"Script error:\s*\n?(.{0,120})",r)
            return 'cm-script-error: '+(m.group(1).split('\n')[0] if m else '')
        if re.search(r"Could not find the exact text|Could not edit file",r): return 'cm-edit-notfound'
    if re.search(r'File "<stdin>"|File "<string>"',r):
        m=re.search(r"\n(\w+Error[^\n]{0,100})",r); return 'py-exc: '+(m.group(1) if m else '?')
    if re.search(r"^\s*(SyntaxError|IndentationError)",r,re.M) and any('py' in o['method'] for o in c['ops']): return 'py-syntax'
    if re.search(r"sed: -e expression|sed: can't read|perl:.*syntax error|Unmatched|unterminated `s'",r): return 'sed-error'
    if re.search(r"\b(NOT FOUND|not found!?|MISSING ANCHOR|no match|anchor not found|0 replacements|count: 0|FAILED TO REPLACE)\b",r[:600]) and any('py' in o['method'] for o in c['ops']): return 'py-reported-notfound'
    if re.search(r"bash: .*(unexpected EOF|syntax error)|here-document .*delimited by end-of-file",r): return 'shell-syntax'
    return None
out=[]
for c in C:
    if not is_edit(c): continue
    f=edit_fail(c)
    if f: out.append((c,f))
if __name__=='__main__':
    cnt=collections.Counter((c['model'],c['arm'],c['source']) for c,f in out)
    tot=collections.Counter((c['model'],c['arm'],c['source']) for c in C if is_edit(c))
    for k in sorted(tot): print(k,'edit calls',tot[k],'failed',cnt[k])
    for c,f in out: print(c['run'],c['turn'],c['model'],c['arm'],c['source'],c['status'],'|',f[:110])
