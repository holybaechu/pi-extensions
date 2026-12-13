# Solve risk: calls that would be "done-eligible" (exit 0, test/check) but work continued afterwards, and pipe-masked failures
import sqlite3, re, sys, collections
sys.path.insert(0,'.')
from base import classify, DB, strip_heredoc
c=sqlite3.connect(DB,uri=True)
FAIL=re.compile(r'(\b[1-9]\d* (failed|errors?)\b|FAILED|BUILD FAILURE|Failures: [1-9]|Errors: [1-9]|Traceback \(most recent|\berror(\[E\d+\])?:|AssertionError|panicked at|npm ERR|FAIL\s)',re.I)
FAILC=re.compile(r'(\b[1-9]\d* (failed|errors?)\b|FAILED|BUILD FAILURE|Failures: [1-9]|Errors: [1-9]|Traceback \(most recent|error(\[E\d+\])?:|AssertionError|panicked at|npm ERR!|^FAIL\b)',re.M)
out=collections.defaultdict(lambda: collections.Counter())
ex=collections.defaultdict(list)
for rid,model,source,arm,status in c.execute("select id,model,source,arm,status from runs where arm='candidate' and exp not like '%direct' and source!='automationbench'").fetchall():
    calls=c.execute("select turn,idx,cmd,result,is_error from calls where run=? order by turn,idx",(rid,)).fetchall()
    labs=[classify(x[2]) for x in calls]
    lastturn=max(x[0] for x in calls)
    k=(model,source[:3]); o=out[k]
    o['runs']+=1
    for i,(t,ix,cmd,res,err) in enumerate(calls):
        L=labs[i]
        if 'test' not in L: continue
        o['test_calls']+=1
        piped = bool(re.search(r'\|\s*(grep|tail|head|awk|sed|cut|sort|wc)',strip_heredoc(cmd or '')))
        failtxt=bool(FAILC.search(res or ''))
        if err: o['test_exit_nonzero']+=1
        elif failtxt:
            o['test_exit0_failtext']+=1
            if piped: o['test_exit0_failtext_piped']+=1
            ex[k].append((rid,t,(cmd or '')[:160].replace('\n',' '),[m.group(0) for m in FAILC.finditer(res or '')][:3]))
        if piped: o['test_piped']+=1
        # passing test call (exit0 no fail text) that is not in the last tool turn: did an edit follow later?
        if not err and not failtxt and t<lastturn:
            later_edit=any('write' in labs[j] for j in range(i+1,len(calls)) if calls[j][0]>t)
            o['pass_not_last']+=1
            if later_edit: o['pass_then_more_edits']+=1
            # was this test call in same call as a write (write&&test pattern = what done would be chained to)?
            if 'write' in L:
                o['writetest_pass_not_last']+=1
                if later_edit: o['writetest_pass_then_edits']+=1
for k in sorted(out): print(k,dict(out[k]))
for k in ex:
    print(k)
    for e in ex[k][:6]: print('  ',e)
