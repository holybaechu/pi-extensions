exec(open('load.py').read())
def look_size_stats(m,s,a):
    R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']==a]
    pre=[];post=[];headlim=0;nl=0;spans=[]
    for rid in R:
        seen_cut=False
        for t in turns[rid]:
            for cl in calls.get((rid,t['idx']),[]):
                res=cl['res'] or ''
                if call_kind(cl)=='look':
                    nl+=1
                    (post if seen_cut else pre).append(len(res))
                    cmd=cl['cmd'] or ''
                    if re.search(r"\|\s*head\b|head -c|head -n",cmd): headlim+=1
                    for a1,b1 in re.findall(r"sed -n '?(\d+),(\d+)p",cmd): spans.append(int(b1)-int(a1))
                    if cl['tool']=='read':
                        try:
                            j=json.loads(cl['args']); spans.append(j.get('limit') or 2000)
                        except: pass
                if 'Full output: /tmp/pi-bash-' in res: seen_cut=True
    md=lambda x: st.median(x) if x else 0
    print(m,s,a[:4],'look med pre-cut %.0f (n=%d) post-cut %.0f (n=%d)'%(md(pre),len(pre),md(post),len(post)),'head-limited %.2f'%(headlim/max(nl,1)),'sed/read span med %.0f n=%d'%(md(spans),len(spans)))
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    for a in ('candidate','default','codemode'): look_size_stats(m,s,a)
