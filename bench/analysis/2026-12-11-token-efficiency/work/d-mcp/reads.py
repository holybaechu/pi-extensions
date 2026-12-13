# Size list compaction, envelope drop, constant-column drop, repeat references over all Shellmode AB results (E1+E2).
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from seg import *
ENV=re.compile(r'^(success: true|invocation_id: \S+|response_uuid: \S+|status: success|result_count: \d+|total_rows: \d+|has_more: false|count: \d+|total: \d+|total_matched: \d+|found: true)$')
SHARED=re.compile(r' \(every row also has (.*)\):$')
def compact_list_line(l):
    # tool [--a <str>] [--b <int>] [--c] [--d <json>]: desc  ->  tool a b:int c:bool d:json: desc
    m=re.match(r'^(\s*)(\S+)((?: \[?--\w+(?: <[^>]+>)?\]?)*): (.*)$',l)
    if not m: return l
    ind,name,fl,desc=m.groups()
    out=[]
    for f in re.finditer(r' (\[?)--(\w+)(?: <([^>]+)>)?\]?',fl):
        opt,k,t=f.groups(); suf='' if t in (None,'str') else ':'+('bool' if t is None else t)
        if t is None: suf=':bool'
        out.append(('' if opt else '*')+k+suf)
    return f"{ind}{name} {' '.join(out)} — {desc}"
for model in ['opus','sonnet']:
    R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
    s=collections.Counter()
    for r in R:
        T,C=attrib(r)
        seen_lines=set(); seen_segs=set(); seen_rows=set()
        for x in C:
            u=x['tpc']*x['unit']; res=x['result'] or ''; cmd=x['cmd'] or ''
            if re.search(r'zapier --list',cmd):
                ls=[l for l in res.split('\n') if re.match(r'^\s*\w+ (\[--|--)',l) or re.match(r'^\s*\w+:',l)]
                old=sum(len(l)+1 for l in res.split('\n') if re.match(r'^\s*[a-z_]+ ',l) and '--' in l)
                new=sum(len(compact_list_line(l))+1 for l in res.split('\n') if re.match(r'^\s*[a-z_]+ ',l) and '--' in l)
                s['list']+=len(res)*u; s['list_comp']+=(old-new)*u; s['list_chars']+=old; s['list_new']+=new
            S,_=segments(res)
            for sg in S:
                for l in sg.split('\n'):
                    if ENV.match(l): s['env']+=(len(l)+1)*u
                    m=SHARED.search(l)
                    if m:
                        parts=split_cells(m.group(1)) if False else re.split(r', (?=\w[\w."]*=)',m.group(1))
                        dead=[p for p in parts if re.search(r'=(false|null|""|\[\]|\{\})$',p)]
                        s['shared_dead']+=sum(len(p)+2 for p in dead)*u
                key=sg.strip()
                if len(key)>40 and key in seen_segs: s['seg_repeat']+=(len(sg)+1)*u; s['seg_repeat_n']+=1
                seen_segs.add(key)
            for l in res.split('\n'):
                if len(l.strip())>=25:
                    if l.strip() in seen_lines: s['line_repeat']+=(len(l)+1)*u
                    seen_lines.add(l.strip())
                # table rows (indented lines in a table) repeated
    print('==',model,'cost $%.3f'%tot)
    for k in ['list','list_comp','env','shared_dead','seg_repeat','line_repeat']: print('  %-12s %.2f%%'%(k,100*s[k]/tot))
    print('  list chars %d -> %d (%.0f%% cut); whole-segment repeats %d'%(s['list_chars'],s['list_new'],100-100*s['list_new']/max(1,s['list_chars']),s['seg_repeat_n']))
