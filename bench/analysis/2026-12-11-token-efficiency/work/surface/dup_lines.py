# Share of tool-result characters that repeat a line (>=20 chars, stripped) already shown earlier in the same run.
import sqlite3, collections
c = sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro', uri=True)
q = """select r.id, r.model, r.source, r.arm, c.turn, c.idx, c.result from calls c join runs r on r.id=c.run
where r.exp not like '%direct' order by r.id, c.turn, c.idx"""
agg = collections.defaultdict(lambda: [0, 0, set()])
seen = {}; cur = None
for rid, m, s, a, t, i, res in c.execute(q):
    if rid != cur: cur = rid; seen = set()
    k = (m, s, a); x = agg[k]; x[2].add(rid)
    new = []
    for line in (res or '').split('\n'):
        x[0] += len(line) + 1
        key = line.strip()
        if len(key) >= 20 and key in seen: x[1] += len(line) + 1
        new.append(key)
    seen.update(n for n in new if len(n) >= 20)
for k, (tot, dup, runs) in sorted(agg.items()):
    print(k, 'runs', len(runs), 'result chars/run', round(tot/len(runs)), 'dup chars/run', round(dup/len(runs)), f'{100*dup/tot:.1f}%')
