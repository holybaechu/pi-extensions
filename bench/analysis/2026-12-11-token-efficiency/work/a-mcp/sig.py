import sys;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-mcp')
from base import *
START=re.compile(r'^(success: |\{"success"|\{")')
def segs(res):
    out=[];cur=None
    for l in (res or '').split('\n'):
        if START.match(l): cur=[l]; out.append(cur)
        elif cur is not None and l.strip(): cur.append(l)
        else: cur=None if not l.strip() else cur
    return ['\n'.join(s) for s in out]
def sig(s):
    if s.startswith('{'):
        ks=re.findall(r'"(\w+)": ',s[:400]); return tuple(k for k in ks if k not in('success','invocation_id','response_uuid','status'))[:2]
    ks=[re.match(r'^(\w+)',l).group(1) for l in s.split('\n')[1:] if re.match(r'^\w',l)]
    return tuple(k for k in ks if k not in('invocation_id','response_uuid','status'))[:2]
if __name__=='__main__':
    S=collections.defaultdict(collections.Counter)
    for m in ['opus','sonnet']:
        for r in runs(m):
            for c in calls(r['id']):
                ts=set(TOOLRE.findall(c['cmd'] or ''))
                if len(ts)==1:
                    t=ts.pop()
                    for s in segs(c['result']): S[t][sig(s)]+=1
    for t,v in sorted(S.items()): print(t,v.most_common(4))
