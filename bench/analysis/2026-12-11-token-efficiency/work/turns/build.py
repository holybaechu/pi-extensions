import sys, json, pickle; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/turns')
from cls import *
c = db()
runs = {}
for r in c.execute("select id,exp,model,arm,task,source,rep,status,cost,turns,n_calls from runs"):
    runs[r[0]] = dict(zip('id exp model arm task source rep status cost turns n_calls'.split(), r))
T = {}
for r in c.execute("select run,idx,input,output,cache_read,cache_write,cost,c_output,c_read,c_write,n_calls,stop,thinking_chars,text_chars,call_chars from turns order by run,idx"):
    d = dict(zip('run idx input output cread cwrite cost c_out c_read c_write n_calls stop think_ch text_ch call_ch'.split(), r)); d['calls'] = []
    T.setdefault(r[0], []).append(d)
for run, turn, idx, tool, cmd, aj, ach, rch, res, err in c.execute("select run,turn,idx,tool,cmd,args_json,arg_chars,result_chars,result,is_error from calls order by run,turn,idx"):
    ks = call_kinds(tool, cmd, aj)
    nseg = None
    if tool == 'codemode': nseg = codemode_kinds(cmd or '')[1]
    elif tool.startswith('bash'): nseg = bash_kinds(cmd or '')[1]
    T[run][turn]['calls'].append(dict(tool=tool, cmd=cmd or '', kinds=sorted(ks), prim=primary(ks), arg_ch=ach, res_ch=rch, res=res or '', err=err, nseg=nseg))
for run, ts in T.items():
    for i, t in enumerate(ts):
        if not t['calls']:
            t['prim'] = 'final' if i == len(ts)-1 else 'textonly'; t['kinds'] = []
        else:
            ks = set().union(*[set(x['kinds']) for x in t['calls']]); t['kinds'] = sorted(ks); t['prim'] = primary(ks)
pickle.dump((runs, T), open('data.pkl', 'wb'))
print(len(runs), sum(len(v) for v in T.values()))
