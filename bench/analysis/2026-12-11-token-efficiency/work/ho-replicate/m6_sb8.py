# Item 6b: the 8 ShellBench tasks present in both DBs: per task, candidate arm, confirm (true limit stated) vs held-out (50KB stated)
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
import statistics as st
CUT=re.compile(r'\[\.\.\. (\d+) lines? omitted\. Full output: (/tmp/pi-bash-[0-9a-f]+\.log)\]')
SB8=('127933','39f287','446234','507c59','78111f','7a1d9e','b6e11d','e75ffc')
HEADN=re.compile(r'\|\s*head(?:\s+-n)?\s+-?(\d+)')
tot=collections.defaultdict(collections.Counter)
for m in ('opus','sonnet'):
    print(m)
    for t in SB8:
        row=[]
        for w in ('cf','ho'):
            c=db(w)
            rs=[r for r in cand_runs(c,w) if r[1]==m and r[2]=='shellbench' and r[3].startswith(t)]
            S=collections.Counter(); hn=[]
            for r in rs:
                for cmd,res,rc in c.execute("select cmd,result,result_chars from calls where run=?",(r[0],)):
                    cmd=cmd or ''; res=res or ''
                    S['calls']+=1
                    if CUT.search(res): S['cuts']+=1; S['cutch']+=rc
                    if re.search(r'\b(find|ls -R|tree)\b',cmd):
                        S['list']+=1
                        if re.search(r'\|\s*head\b|sed -n',cmd): S['listcut']+=1
                    hn+= [int(x) for x in HEADN.findall(cmd)]
                    S['rch']+=rc
                S['cost']+=r[4]; S['solved']+=r[5]=='solved'; S['turns']+=r[6]
            n=len(rs)
            for k,v in S.items(): tot[(m,w)][k]+=v
            tot[(m,w)]['n']+=n
            row.append(f"{w}: n={n} ${S['cost']/n:.3f} solved {S['solved']} turns {S['turns']/n:.1f} cuts/run {S['cuts']/n:.2f} self-cut listings {S['listcut']}/{S['list']} result ch/run {S['rch']/n:.0f} head-N median {st.median(hn) if hn else '-'}")
        print('  ',t,' | '.join(row))
for k,S in sorted(tot.items()):
    n=S['n']; print(k,f"n={n} $/run {S['cost']/n:.4f} solved {S['solved']} turns {S['turns']/n:.2f} cuts/run {S['cuts']/n:.2f} self-cut listings {S['listcut']}/{S['list']} result ch/run {S['rch']/n:.0f} calls/run {S['calls']/n:.1f}")
