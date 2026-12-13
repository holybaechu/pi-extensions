import json,collections,re,sys
C=[json.loads(l) for l in open('D:/Projects/epsilon/.audit/edge3/work/edits/calls.jsonl')]
NON=('nowrite','other','-dyn')
def is_edit(c): return any(not o['method'].endswith(NON) for o in c['ops'])
FAIL=re.compile(r"Traceback \(most recent|AssertionError|SyntaxError|IndentationError|Could not find|not found in|NOT FOUND|No such file|did not match|NameError|Error: |MISSING|patch failed|unterminated|sed: -e|count=0|\b0 replacements|nothing to replace|ParseError|unexpected EOF|syntax error",re.I)
rows=[]
for c in C:
    if not is_edit(c): continue
    r=c['result'] or ''
    m=FAIL.search(r)
    rows.append((c,m.group(0) if m else None))
cnt=collections.Counter((c['model'],c['arm'],bool(m)) for c,m in rows)
for k in sorted(cnt): print(k,cnt[k])
if len(sys.argv)>1:
    import random; random.seed(int(sys.argv[1]))
    xs=[(c,m) for c,m in rows if m]
    for c,m in random.sample(xs,min(15,len(xs))):
        i=c['result'].find(m) if m in c['result'] else 0
        print('=====',c['run'],c['turn'],c['arm'],c['model'],repr(m),'|',c['result'][max(0,i-200):i+200].replace('\n','\n'))
