import pickle, statistics as st, re, sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/turns')
from cls import codemode_kinds, bash_kinds, JSSTR
from collections import defaultdict, Counter
runs, T = pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
E1=[r for r in runs.values() if 'direct' not in r['exp'] and r['source']!='automationbench']
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    print(f'### {model} {src}')
    for arm in ('candidate','default','codemode'):
        rs=[r for r in E1 if r['model']==model and r['source']==src and r['arm']==arm]
        nturn=0; ncallturn=0; multi=0; ncalls=0; segs=0; argch=0; wrap=0; toolops=0; loops=0; kinds_per_call=[]; thinkch=0; out=0
        for r in rs:
            for t in T[r['id']]:
                nturn+=1; thinkch+=t['think_ch']; out+=t['output']
                if not t['calls']: continue
                ncallturn+=1; multi+= len(t['calls'])>1
                for c in t['calls']:
                    ncalls+=1; argch+=c['arg_ch']
                    if c['tool']=='codemode':
                        ks,n,inner=codemode_kinds(c['cmd']); toolops+=n
                        s=sum(bash_kinds(x[1])[1] if x[0]=='bash' else 1 for x in inner) or 1; segs+=s
                        innerch=sum(len(x[1]) for x in inner if x[0]=='bash')
                        # wrapper = script chars not inside bash command strings or edit texts; approx script minus bash strings minus oldText/newText/content strings
                        body=sum(len(m.group(0)) for m in re.finditer(r"(oldText|newText|content)\s*:\s*"+JSSTR, c["cmd"], re.S))
                        wrap+=max(0,len(c['cmd'])-innerch-body)
                        loops+= bool(re.search(r"\bfor\s*\(|\.map\(|Promise\.all|forEach",c['cmd']))
                    elif c['tool'].startswith('bash'):
                        segs+=bash_kinds(c['cmd'])[1]; toolops+=1
                    else: segs+=1; toolops+=1
                    kinds_per_call.append(len(set(c['kinds'])-{'NOOP','FS','GIT'}))
        n=len(rs)
        print(f'  {arm:9} turns/run {nturn/n:5.2f} callturns {ncallturn/n:5.2f} calls/callturn {ncalls/ncallturn:.2f} multi-call turns {100*multi/ncallturn:4.1f}% | tool ops/run {toolops/n:5.2f} shell segments/run {segs/n:5.1f} segs/call {segs/ncalls:.2f} | arg ch/run {argch/n:6.0f} wrapper ch/run {wrap/n:5.0f} | loops in {loops} scripts | think ch/run {thinkch/n:5.0f} out tok/run {out/n:5.0f} out/turn {out/nturn:4.0f}')
