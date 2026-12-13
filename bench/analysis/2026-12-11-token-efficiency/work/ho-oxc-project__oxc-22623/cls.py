import sqlite3,re,json,sys
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/heldout.db?mode=ro',uri=True)
P={'opus':(20,5,0.2,4),'sonnet':(10,2.5,0.1,2)}
SRC=re.compile(r'builder\.rs|unresolved_stack\.rs|Vec as ArenaVec')
def kind(tool,cmd):
    s=cmd
    if tool in('edit','write'): return 'edit'
    ed = bool(re.search(r"open\([^)]*,\s*'w'\)|tools\.edit|tools\.write|sed -i|>> ?crates|> ?crates|\.snap\.new\"? \"?\$\{f%|mv \$f\.snap\.new|mv \"\$f\"|grep -v '\^assertion_line' \$f|cargo insta accept|INSTA_UPDATE=always|cat >> crates|python3 /tmp/fix",s))
    if ed: return 'edit'
    if re.search(r'cargo |just |oxlint|target/debug',s): return 'test'
    if re.search(r'git (diff|status)',s) and not re.search(r'sed -n|grep -n',s): return 'git'
    return 'explore'
def runs():
    return c.execute("select id,model,arm,rep,status,cost,c_warm from runs where task like 'oxc%' order by model,arm,rep").fetchall()
def table(run):
    turns=c.execute("select idx,output,cache_read,cache_write,cost,c_output,c_read,c_write,thinking_chars,text_chars,call_chars,n_calls from turns where run=? order by idx",(run,)).fetchall()
    calls={}
    for t,i,tool,cmd,rc,err,res in c.execute("select turn,idx,tool,cmd,result_chars,is_error,result from calls where run=? order by turn,idx",(run,)):
        calls.setdefault(t,[]).append((tool,cmd or '',rc,err,res or ''))
    return turns,calls
if __name__=='__main__':
    for id,model,arm,rep,st,cost,warm in runs():
        turns,calls=table(id)
        print(f'#### {id} {model} {arm} r{rep} {st} ${cost:.4f}')
        for t in turns:
            cl=calls.get(t[0],[])
            ks=','.join(kind(x[0],x[1])+('S' if kind(x[0],x[1])=='edit' and SRC.search(x[1]) else '') for x in cl) or 'FINAL'
            desc=' || '.join((x[1].replace('\n',' ')[:110]+(' [ERR]' if x[3] else '')+f' r{x[2]}') for x in cl)
            print(f' t{t[0]:>2} {ks:<10} ${t[4]:.4f} out{t[1]:>5} cw{t[3]:>6} | {desc}')
