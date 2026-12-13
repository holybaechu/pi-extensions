import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20e-6,5e-6,0.2e-6),'sonnet':(10e-6,2.5e-6,0.1e-6)}
def ev(run,turn,idx=None,whole_turn=False,label=''):
    model,cost=db.execute("select model,cost from runs where id=?",(run,)).fetchone()
    po,pw,pr=P[model]
    nt=db.execute("select max(idx) from turns where run=?",(run,)).fetchone()[0]
    later=nt-turn  # turns after this one that re-read
    q="select sum(result_chars),sum(arg_chars),count(*) from calls where run=? and turn=?"+("" if idx is None else " and idx=%d"%idx)
    rc,ac,n=db.execute(q,(run,turn)).fetchone()
    tout,tread=db.execute("select output,cache_read from turns where run=? and idx=?",(run,turn)).fetchone()
    ncalls=db.execute("select count(*) from calls where run=? and turn=?",(run,turn)).fetchone()[0]
    rtok=rc/2.43
    if whole_turn:
        out=tout; overhead=tread*pr  # the extra turn's own re-read of context
    else:
        out=ac/3.0; overhead=0
    d=out*po+rtok*pw+rtok*pr*later+overhead
    print(f"{run} t{turn}{'' if idx is None else '.'+str(idx)} {label}: res {rc}c ~{rtok:.0f}tok, out {out:.0f}tok, later {later}, turn-overhead ${overhead:.4f} => ${d:.4f} ({100*d/cost:.1f}% of run ${cost:.4f})")
    return d
import sys
for a in [
 (12,3,None,True,'re-read codex 760-839 + gemini 676-700 after cap cut (t1,t2)'),
 (12,5,None,True,'re-read test_codex_auth 60-110 after cap cut t1'),
 (95,5,None,True,'re-read test_codex_auth 40-105 after cap cut t1 (+exec_as grep)'),
 (178,4,None,True,'re-read test_codex_auth 40-110 after cap cut t1 (+docs grep)'),
 (264,2,None,True,'sed 649-672 gemini (cut in t1) + test file 80-400'),
 (264,3,None,True,'sed 618-648 gemini (cut in t1)'),
 (12,7,None,True,'git status after full test run'),
 (95,7,None,True,'git status after full test run'),
 (178,6,None,True,'git status after full test run'),
 (10,1,2,False,'full read gemini_cli.py 27.8k'),
 (96,1,1,False,'full read gemini_cli.py 27.8k'),
 (11,0,0,False,'cat gemini_cli.py 30k'),
 (346,0,0,False,'cat gemini_cli.py 29.6k'),
 (180,1,0,False,'40k chars codex+test+gemini (codemode cap)'),
 (10,3,None,True,'grep exec_as_agent env'),
 (10,4,None,True,'sed base.py 300-365'),
 (10,5,None,True,'sed base.py 270-300'),
 (10,8,None,True,'full unit rerun after subset'),
 (96,7,None,True,'full unit rerun after subset'),
 (96,3,None,True,'docs grep no output'),
 (179,7,None,True,'full unit rerun'),
 (432,4,None,True,'test rerun after silent failed edit'),
 (432,5,None,True,'git diff to find failed edit'),
 (432,6,None,True,'redo edit'),
 (432,3,0,False,'failed edit call args (11965c)'),
 (347,4,None,True,'fix leftover Gemini( / openai/o3 in ported tests'),
 (431,4,None,True,'fix leftover Gemini( / codex_dir in ported tests'),
 (348,5,None,True,'test debug'),(348,6,None,True,'test debug'),(348,7,None,True,'test debug'),(348,8,None,True,'test fix+rerun'),
 (262,4,None,True,'trim copied codex run tests'),
 (94,6,None,True,'full unit run 274s'),
]:
    ev(*a)
