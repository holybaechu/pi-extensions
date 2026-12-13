import json,glob,os,collections
W='C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/bench/results'
def load():
    out={}
    for d in sorted(glob.glob(W+'/*/runs.jsonl')):
        exp=os.path.basename(os.path.dirname(d))
        rs=[json.loads(l) for l in open(d,encoding='utf-8') if l.strip()]
        out[exp]=rs
    return out
if __name__=='__main__':
    D=load()
    for exp,rs in D.items():
        c=collections.Counter((r['arm'],r['source'],r.get('settings',{}).get('shellmode','')[:7],r.get('settings',{}).get('pi'),r['model'][7:12]) for r in rs)
        st=collections.Counter(r['status'] for r in rs)
        print(exp,dict(st))
        for k,v in sorted(c.items()): print('   ',k,v)
