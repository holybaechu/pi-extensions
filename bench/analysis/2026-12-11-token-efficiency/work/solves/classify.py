# Cause per unsolved E1 coding run. Task-level default + run overrides, each checked against verifier text + coverage.json.
# Codes: SPEC task/rubric demands something not inferable or deliberately excluded by every arm; REASON wrong conclusion from evidence the run saw;
# WRITE deliverable omits an item/citation the run had seen; JUDGE identical pattern passed in a sibling run (judge inconsistency);
# UNREAD decisive file never opened (model choice); TOOLCUT decisive file lost in a Shellmode cut and not recovered;
# INFRA provider stall; INSTR stopped to ask user.
import sqlite3,collections,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
task_default={'harbor-framework':'SPEC','a2439e':'SPEC','79115d':'REASON','HKUDS':'REASON','langchain4j':'REASON','fallow':'REASON','helidon':'REASON',
 'apache__hugegraph':'REASON','78111f':'REASON','7a1d9e':'WRITE','127933':'WRITE','3b2664':'WRITE','bb5136':'WRITE','39f287':'WRITE','446234':'REASON','kubernetes':'INSTR'}
over={187:'INFRA',
 # 446234 Opus: every failing payment-safety pattern has a passing twin (34,35,118,204)
 120:'JUDGE',203:'JUDGE',36:'JUDGE',119:'JUDGE',202:'JUDGE',454:'JUDGE',
 # 39f287 Opus: generic telemetry/gating citation passed in run 30, failed in 29,112,114,198; 28 missed the warning file (real WRITE)
 29:'JUDGE',112:'JUDGE',114:'JUDGE',198:'JUDGE',
 # never opened decisive file
 283:'UNREAD',451:'UNREAD',368:'UNREAD',299:'UNREAD',382:'UNREAD',446:'UNREAD',278:'UNREAD',
 284:'TOOLCUT'}
rows=[]
for id,m,a,t,src,c in db.execute("select id,model,arm,task,source,cost from runs where exp not like '%direct' and source!='automationbench' and status='unsolved'"):
  code=over.get(id) or next(v for k,v in task_default.items() if t.startswith(k))
  rows.append((id,m,a,t,src,c,code))
json.dump(rows,open('causes.json','w'))
C=collections.defaultdict(lambda:[0,0.0])
for id,m,a,t,src,c,code in rows: C[(m,code)][0]+=1; C[(m,code)][1]+=c
for m in ('opus','sonnet'):
  n=sum(v[0] for k,v in C.items() if k[0]==m)
  print(m,'unsolved',n, {k[1]:(v[0],round(v[1],2)) for k,v in sorted(C.items(),key=lambda x:-x[1][0]) if k[0]==m})
A=collections.Counter((m,a,code) for id,m,a,t,src,c,code in rows)
for m in ('opus','sonnet'):
  for a in ('candidate','default','codemode'):
    print(m,a,{k[2]:v for k,v in A.items() if k[0]==m and k[1]==a})
