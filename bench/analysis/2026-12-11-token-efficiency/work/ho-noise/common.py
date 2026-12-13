import sys, math, statistics, random, collections
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-noise')
sys.path.insert(0,'C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/bench')
import stats as BS
from load import load
D=load()
def mdl(r): return 'opus' if 'opus' in r['model'] else 'sonnet'
def costs(exp, arm, source=None):
    out=collections.defaultdict(list)
    for r in D[exp]:
        if r['arm']==arm and (source is None or r['source']==source):
            out[r['task']].append(r['cost_usd'])
    return dict(out)
def srcmap():
    m={}
    for rs in D.values():
        for r in rs: m[r['task']]=r['source']
    return m
SRC=srcmap()
# Shellmode slots on held-out coding tasks (same 8 SWE + 8 SB tasks)
HO_SLOTS={
 'opus':[('ab-heldout-opus-5-5-codemode-default','candidate'),('ab-heldout-opus-5-5-output-cap','baseline'),('ab-heldout-opus-5-5-output-cap','candidate'),
         ('ab-heldout-opus-5-5-prompt','baseline'),('ab-heldout-opus-5-5-prompt','candidate'),('ab-heldout-opus-5-5-shell-edits-prompt','baseline'),('ab-heldout-opus-5-5-shell-edits-prompt','candidate')],
 'sonnet':[('ab-heldout-sonnet-5-5-codemode-default','candidate'),('ab-heldout-sonnet-5-5-output-cap','baseline'),('ab-heldout-sonnet-5-5-output-cap','candidate'),
         ('ab-heldout-sonnet-5-5-shell-edits','baseline'),('ab-heldout-sonnet-5-5-shell-edits','candidate'),('aa-heldout-sonnet-5-5-20261206','baseline'),('aa-heldout-sonnet-5-5-20261206','candidate')]}
CONF={'opus':'confirm-opus-5-5-stock-pi','sonnet':'confirm-sonnet-5-5-stock-pi'}
HOCD={'opus':'ab-heldout-opus-5-5-codemode-default','sonnet':'ab-heldout-sonnet-5-5-codemode-default'}
def med(x): return statistics.median(x)
def gm(xs): return math.exp(statistics.fmean([math.log(x) for x in xs]))
def ratios_from(cand, base):
    return {t: med(cand[t])/med(base[t]) for t in cand if t in base}
def prim(ratios):
    logs=[math.log(v) for v in ratios.values()]
    p,_=BS.sign_flip_p(logs) if len(logs)<=20 else (zp(logs),False)
    return math.exp(statistics.fmean(logs)), p
NORM=statistics.NormalDist()
def zp(logs):
    s=sum(logs); q=math.sqrt(sum(x*x for x in logs))
    return 2*(1-NORM.cdf(abs(s)/q)) if q>0 else 1.0
def boot_R(logs, B=20000, seed=1):
    rng=random.Random(seed); n=len(logs); out=[]
    for _ in range(B):
        out.append(statistics.fmean(rng.choice(logs) for _ in range(n)))
    out.sort()
    return math.exp(out[int(.025*B)]), math.exp(out[int(.975*B)]), sum(o>=0 for o in out)/B
def boot2(cand, base, B=5000, seed=2):
    """two-level: resample tasks, then reps within each arm"""
    rng=random.Random(seed); tasks=[t for t in cand if t in base]; out=[]
    for _ in range(B):
        ls=[]
        for _ in tasks:
            t=rng.choice(tasks)
            c=[rng.choice(cand[t]) for _ in cand[t]]; b=[rng.choice(base[t]) for _ in base[t]]
            ls.append(math.log(med(c)/med(b)))
        out.append(statistics.fmean(ls))
    out.sort()
    return math.exp(out[int(.025*B)]), math.exp(out[int(.975*B)]), sum(o>=0 for o in out)/B
