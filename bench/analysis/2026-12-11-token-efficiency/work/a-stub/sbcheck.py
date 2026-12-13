import sqlite3,sys,re,collections
sys.argv=['x']
exec(open('D:/Projects/epsilon/.audit/edge3/work/a-stub/replay.py').read().split("runs=c.execute")[0])
runs=c.execute("select id,model,source,status from runs where arm='candidate' and exp in ('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi') and source in ('swe-rebench','shellbench')").fetchall()
agg=collections.defaultdict(list)
for rid,model,src,stt in runs:
    T=c.execute("select max(idx) from turns where run=?",(rid,)).fetchone()[0]
    ft=c.execute("select text from turns where run=? and idx=?",(rid,T)).fetchone()[0] or ''
    for t,i,cmd,res,err in c.execute("select turn,idx,cmd,result,is_error from calls where run=? order by turn,idx",(rid,)):
        if err: continue
        for k,s,e in spans(cmd or ''):
            b=cmd[s:e]
            if e-s<2000: continue
            lines=[l.strip() for l in b.split('\n') if len(l.strip())>=15]
            vis=sum(1 for l in lines if l in (res or ''))/max(1,len(lines))
            later=c.execute("select group_concat(cmd,'\n'), group_concat(result,'\n') from calls where run=? and turn>?",(rid,t)).fetchone()
            latercmd=later[0] or ''; laterres=later[1] or ''
            vis_later=sum(1 for l in lines if l in laterres)/max(1,len(lines))
            infinal=sum(1 for l in lines if l in ft)/max(1,len(lines))
            agg[(model,src,k)].append((rid,t,T,round(vis,2),round(vis_later,2),round(infinal,2),len(b),len(ft)))
for key,v in sorted(agg.items()):
    n=len(v); 
    print(key,'n',n,'shown-in-own-result>=0.5:',sum(1 for x in v if x[3]>=0.5),'shown-later>=0.5:',sum(1 for x in v if x[4]>=0.5),'at T-1:',sum(1 for x in v if x[1]==x[2]-1),'final-msg quotes>=0.2:',sum(1 for x in v if x[5]>=0.2), 'median body',sorted(x[6] for x in v)[n//2])
