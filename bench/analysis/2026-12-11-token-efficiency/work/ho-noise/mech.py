import sqlite3, math, statistics, collections
Z=1.959964+0.841621
rows=[]
for db in ('edge3','heldout'):
    c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/%s.db?mode=ro'%db,uri=True)
    turns=collections.defaultdict(list)
    for r in c.execute("select run,idx,input,output,cache_read,cache_write,n_calls,cost,c_output from turns order by run,idx"): turns[r[0]].append(r)
    longc=collections.defaultdict(set)
    for run,turn in c.execute("select run,turn from calls where tool_ms>300000"): longc[run].add(turn)
    for (rid,exp,model,arm,task,source,rep,status,cost,n_calls,t_output,result_chars,t_write,ncalls2) in c.execute("select id,exp,model,arm,task,source,rep,status,cost,n_calls,t_output,result_chars,t_write,n_calls from runs"):
        if exp.endswith('direct'): continue
        T=turns[rid]
        last=T[-1]
        tool_turns=[t for t in T if t[6]>0]
        out_tool=sum(t[3] for t in tool_turns)
        d=dict(db=db,model=model,arm=arm,task=task,source=source,status=status,cost=cost,
               out_per_call=out_tool/max(n_calls,1), out_total=t_output, turns=len(T),
               final_share=last[7]/cost, final_out=last[3], ends_on_tool=int(last[6]>0),
               zero_read=sum(1 for t in T[1:] if t[4]==0), zero_after_long=sum(1 for i,t in enumerate(T[1:],1) if t[4]==0 and (i-1) in longc[rid]),
               long_calls=len(longc[rid]), first_req=T[0][2]+T[0][4]+T[0][5], res_per_call=result_chars/max(n_calls,1), cw=t_write)
        rows.append(d)
def within_sd(vals_by_task, log=True):
    vs=[]
    for xs in vals_by_task.values():
        xs=[x for x in xs]
        if len(xs)<2: continue
        if log:
            if min(xs)<=0: return None
            xs=[math.log(x) for x in xs]
        vs.append(statistics.variance(xs))
    return math.sqrt(statistics.fmean(vs))
metrics=[('cost',True),('out_per_call',True),('out_total',True),('turns',True),('res_per_call',True),('first_req',True),('final_share',False),('final_out',True),('ends_on_tool',False),('zero_read',False),('zero_after_long',False),('long_calls',False)]
for m in ('opus','sonnet'):
    for s in ('swe-rebench','shellbench'):
        print('== %s %s Shellmode arm'%(m,s))
        for db in ('edge3','heldout'):
            sel=[r for r in rows if r['model']==m and r['source']==s and r['arm']=='candidate' and r['db']==db]
            for name,lg in metrics:
                by=collections.defaultdict(list)
                for r in sel: by[r['task']].append(r[name])
                mean=statistics.fmean(r[name] for r in sel)
                sd=within_sd(by,lg)
                if sd is None: sd=within_sd(by,False); lg=False
                if lg:
                    # tasks needed with 3 reps, per-task mean of log, to detect a 5% / 10% change
                    st=sd*math.sqrt(2/3)
                    n5=math.ceil((Z*st/abs(math.log(.95)))**2); n10=math.ceil((Z*st/abs(math.log(.90)))**2)
                    print('  %-7s %-15s mean %10.3f | within-task rep SD(log) %.3f | tasks@3 reps for 80%%: 5%% %4d, 10%% %3d'%(db,name,mean,sd,n5,n10))
                else:
                    print('  %-7s %-15s mean %10.4f | within-task rep SD %.4f (absolute) | n runs %d'%(db,name,mean,sd,len(sel)))
# all arms: final-turn share and ends_on_tool, zero-read after long, per model/source/arm
print('== by arm (both dbs): runs, ends_on_tool, final-turn share, zero-read turns after a >300s call / long calls')
agg=collections.defaultdict(list)
for r in rows: agg[(r['model'],r['source'],r['db'],r['arm'])].append(r)
for k,v in sorted(agg.items()):
    print('  ',k,len(v),'ends_on_tool %.3f final_share %.3f zero_after_long %d / long_calls %d zero_read %d'%(statistics.fmean(x['ends_on_tool'] for x in v),statistics.fmean(x['final_share'] for x in v),sum(x['zero_after_long'] for x in v),sum(x['long_calls'] for x in v),sum(x['zero_read'] for x in v)))
