# Test/build calls that exit 0 while their output shows failures: masked by a pipe only, or by ';' / '||' sequencing
# (pipefail does not help the latter when `&& shellmode done` is appended at the end).
import sqlite3, re, sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-finish')
from last import strip_heredoc, TEST
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
FAIL=re.compile(r"(\bFAILED\b|BUILD FAILURE|panicked|Tests run: \d+, Failures: [1-9]|Errors: [1-9]|\b[1-9]\d* failed\b|\b[1-9]\d* errors?\b|^FAIL\b|Traceback \(most recent)",re.M)
for m in ['opus','sonnet']:
    tot=0; masked=[]
    for rid,t,cmd,res,err in db.execute("select c.run,c.turn,c.cmd,c.result,c.is_error from calls c join runs r on r.id=c.run where r.arm='candidate' and r.model=? and r.source='swe-rebench'",(m,)):
        s=strip_heredoc(cmd or '')
        if not TEST.search(s): continue
        tot+=1
        if err or not FAIL.search(res or ''): continue
        # find the segment containing the test
        tail=s[TEST.search(s).end():]
        seq=bool(re.search(r";|\|\||\n|&\s", tail))
        masked.append((rid,t,'seq' if seq else 'pipe'))
    from collections import Counter
    print(m,'test calls',tot,'exit0-with-failure',len(masked),Counter(x[2] for x in masked))
    print('  ',masked)
