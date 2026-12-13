import sqlite3,os,json,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
rows=db.execute("select id,exp,model,arm,task,rep,status,cost,turns,trial_dir from runs where source='automationbench' order by task,model,exp,arm,rep").fetchall()
out=[]
for id,exp,model,arm,task,rep,st,cost,turns,td in rows:
    try: a=json.load(open(os.path.join(td,'verifier/assertion_results.json')))
    except Exception as e: a={'err':str(e)}
    fails=[x for x in a.get('assertion_results',[]) if not x['passed'] and not x.get('excluded')]
    n=len([x for x in a.get('assertion_results',[]) if not x.get('excluded')])
    e='E2' if exp.endswith('direct') else 'E1'
    print(id,e,model,arm,task,rep,st,round(cost,3),turns,f"{n-len(fails)}/{n}",a.get('partial_credit'))
    for f in fails: print('   FAIL',f['type'],json.dumps(f['params'])[:200])
