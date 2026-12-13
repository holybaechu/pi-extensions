import sqlite3,re,json,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
def lab(cmds, tools, res, ms, err):
    s=' ;; '.join(cmds)
    if any('timed out' in (r or '') for r in res): return 'deadend'
    edit = ('tools.edit' in s) or ('edit' in tools) or ('write' in tools) or re.search(r"python3 - <<|cat >> |cat > [^/]|sed -i|open\(p,'w'\)",s)
    test = re.search(r'go (test|build|vet)|gofmt',s)
    if edit: return 'edit+test' if test else 'edit'
    if re.search(r'git (stash|checkout)|/tmp/r.go',s) and test: return 'verify'
    if test: return 'test'
    if re.search(r'git status|git diff',s): return 'verify'
    return 'explore'
rows=[]
for rid,model,arm,rep,status,cost in db.execute("select id,model,arm,rep,status,cost from runs where task like 'rest-sh%' order by model,arm,rep"):
    turns=db.execute("select idx,output,c_output,c_write,c_read,thinking_chars,text_chars,call_chars,cost from turns where run=? order by idx",(rid,)).fetchall()
    n=len(turns)
    for i,t in enumerate(turns):
        calls=db.execute("select tool,cmd,args_json,result,tool_ms,is_error from calls where run=? and turn=?",(rid,t[0])).fetchall()
        cmds=[(c[1] or c[2] or '') for c in calls]
        L = 'final' if not calls else lab(cmds,[c[0] for c in calls],[c[3] for c in calls],[c[4] for c in calls],[c[5] for c in calls])
        nxt = turns[i+1] if i+1<n else None
        tc=(t[5] or 0)+(t[6] or 0)+(t[7] or 0)+1
        out=t[2]
        rows.append(dict(run=rid,model=model,arm=arm,rep=rep,turn=t[0],label=L,
            o_args=out*(t[7] or 0)/tc,o_think=out*(t[5] or 0)/tc,o_text=out*(t[6] or 0)/tc,
            w_next=nxt[3] if nxt else 0, r_next=nxt[4] if nxt else 0,
            prefix=(t[3]+t[4]) if i==0 else 0, cmd=cmds[0][:90].replace('\n',' ') if cmds else ''))
json.dump(rows,open('rows.json','w'))
if '-p' in sys.argv:
    for r in rows: print(r['run'],r['arm'][:4],r['turn'],r['label'],r['cmd'])
