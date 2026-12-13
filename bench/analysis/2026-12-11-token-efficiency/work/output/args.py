"""Classify call-argument characters into payload vs syntax overhead, per arm/model/source (coding tasks).

Char classes:
  payload: file_body (heredoc/cat>/write content), new (replacement text), old (anchor text restated),
           script (analysis-script code), cmdline (the command proper: program, paths, patterns, flags)
  overhead: cd, redir (2>&1, 2>/dev/null), cap (| head/| tail), sep (echo separators, echo done),
            heredoc (<<'EOF' + closing delimiter), boiler (edit-script code around replace strings),
            keys (JSON keys/braces of edit/write tool args; JS call syntax in codemode), timeout (timeout field)
Cost: chars * 0.41 tok/char * (out price + cache write 0.25x on next request + 0.01x per later turn read).
"""
import sqlite3, re, json, io, tokenize, collections, sys

db = sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro', uri=True)
P = {'opus': 20e-6, 'sonnet': 10e-6}
TPC = 0.41
HD = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_]\w*)\1([^\n]*)\n(.*?)\n\2(?=\n|$|\s*\)|\s*;|\s*&)", re.S)
CDP = re.compile(r"(?:^|(?<=[;&\n(]))\s*cd\s+(\"[^\"]*\"|'[^']*'|[^\s;&|]+)\s*(?:&&|;|\n)")
REDIR = re.compile(r"\s*\d?>&\d|\s*\d>\s*/dev/null|\s*&>\s*/dev/null")
CAP = re.compile(r"\s*\|\s*(?:head|tail)(?:\s+-n)?(?:\s+-?\+?\d+)?(?=\s*(?:$|[;&|)\n]))")
SEP = re.compile(r"(?:^|(?<=[;&\n]))\s*echo(?:\s+-e)?(?:\s+(?:\"[=\-#*~ ]*[^\"\n]{0,60}\"|'[=\-#*~ ]*[^'\n]{0,60}'|[=\-#*~]+\S*|done|ok|---))?\s*(?:;|&&|\n|$)")


def py_split(body, edit):
    """Return Counter of classes for a python script body."""
    out = collections.Counter()
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(body).readline))
    except Exception:
        out['boiler' if edit else 'script'] += len(body)
        return out
    strs = []
    for i, t in enumerate(toks):
        if t.type == tokenize.STRING or (t.type == getattr(tokenize, 'FSTRING_START', -1)):
            strs.append(i)
    # map line/col to offsets
    lines = body.split('\n')
    offs = [0]
    for l in lines:
        offs.append(offs[-1] + len(l) + 1)
    def span(t):
        return offs[t.start[0] - 1] + t.start[1], offs[t.end[0] - 1] + t.end[1]
    strchars = 0
    roles = {}
    # names and string tokens used as anchors: first arg of .replace/.index/.find/.split/.count/.rindex, or `X in s`
    sig = [x for x in toks if x.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.COMMENT)]
    pos = {id(x): n for n, x in enumerate(sig)}
    oldnames, oldtok, newnames = set(), set(), set()
    for n, x in enumerate(sig):
        if x.string in ('replace', 'index', 'find', 'split', 'count', 'rindex', 'rfind', 'partition') and n >= 1 and sig[n - 1].string == '.' and n + 2 < len(sig) and sig[n + 1].string == '(':
            a = sig[n + 2]
            if a.type == tokenize.NAME: oldnames.add(a.string)
            elif a.type == tokenize.STRING: oldtok.add(id(a))
            if x.string == 'replace':
                # second arg after the comma at depth 0
                d = 0
                for m in range(n + 2, min(len(sig), n + 400)):
                    s_ = sig[m].string
                    if s_ in '([{': d += 1
                    elif s_ in ')]}':
                        if d == 0: break
                        d -= 1
                    elif s_ == ',' and d == 0:
                        if m + 1 < len(sig) and sig[m + 1].type == tokenize.NAME: newnames.add(sig[m + 1].string)
                        break
        if x.string == 'in' and n >= 1 and sig[n - 1].type == tokenize.STRING:
            oldtok.add(id(sig[n - 1]))
        if x.string == 'in' and n >= 1 and sig[n - 1].type == tokenize.NAME:
            oldnames.add(sig[n - 1].string)
    for n, x in enumerate(sig):
        if x.type == tokenize.STRING and n >= 2 and sig[n - 1].string == '=' and sig[n - 2].type == tokenize.NAME:
            if sig[n - 2].string in oldnames: oldtok.add(id(x))
    for k, i in enumerate(strs):
        t = toks[i]
        if t.type != tokenize.STRING:
            continue
        a, b = span(t)
        L = b - a
        strchars += L
        # role: first arg of .replace( / second arg
        prev = [x for x in toks[max(0, i - 3):i] if x.type not in (tokenize.NL, tokenize.NEWLINE)]
        role = 'old' if (edit and id(t) in oldtok) else None
        if role:
            pass
        elif len(prev) >= 3 and prev[-1].string == '(' and prev[-2].string == 'replace' and prev[-3].string == '.':
            role = 'old'
        elif len(prev) >= 2 and prev[-1].string == ',':
            # find whether previous string token was an 'old'
            pj = i - 2
            if pj >= 0 and roles.get(pj) == 'old':
                role = 'new'
        if role is None:
            role = ('new' if L > 40 else 'small') if edit else 'script'
        roles[i] = role
        out[role] += L
    if not edit:
        out['script'] += len(body) - strchars
        if out.get('small'):
            out['script'] += out.pop('small')
    else:
        out['boiler'] += len(body) - strchars
        out['boiler'] += out.pop('small', 0)
    return out


def bash_split(cmd):
    out = collections.Counter()
    rest = []
    last = 0
    for m in HD.finditer(cmd):
        pre = cmd[last:m.start()]
        line_start = cmd.rfind('\n', 0, m.start()) + 1
        host = cmd[line_start:m.start()]
        body = m.group(4)
        out['heredoc'] += len(m.group(0)) - len(body) - len(m.group(3))
        rest.append(pre)
        rest.append(m.group(3))
        if re.search(r"\bpython3?\b", host):
            edit = bool(re.search(r"\.write\(|write_text|\.writelines\(", body))
            out.update(py_split(body, edit))
        elif re.search(r"\b(cat|tee)\b", host) and '>' in host or re.search(r"\btee\b", host):
            out['file_body'] += len(body)
        elif re.search(r"\b(node|perl|ruby|sh|bash)\b", host):
            out['script'] += len(body)
        else:
            out['file_body'] += len(body)
        last = m.end()
    rest.append(cmd[last:])
    s = '\n'.join(rest)
    for name, rx in (('cd', CDP), ('redir', REDIR), ('cap', CAP), ('sep', SEP)):
        n = sum(len(x.group(0)) for x in rx.finditer(s))
        out[name] += n
        s = rx.sub(' ' if name != 'cd' else '', s)
    out['cmdline'] += len(s.strip())
    return out


JSKEY = re.compile(r"(oldText|newText|content)\s*:\s*(`(?:\\.|[^`\\])*`|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')", re.S)
JSSTR = re.compile(r"(`(?:\\.|[^`\\])*`|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')", re.S)


def code_split(code):
    out = collections.Counter()
    s = code
    for m in JSKEY.finditer(code):
        role = {'oldText': 'old', 'newText': 'new', 'content': 'file_body'}[m.group(1)]
        out[role] += len(m.group(2))
    s = JSKEY.sub('', code)
    # bash command strings inside tools.bash({command: "..."}) -> run bash_split on them
    for m in re.finditer(r"command\s*:\s*(`(?:\\.|[^`\\])*`|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')", s, re.S):
        inner = m.group(1)[1:-1]
        sub = bash_split(inner)
        out.update(sub)
        out['keys'] += 2
    s = re.sub(r"command\s*:\s*(`(?:\\.|[^`\\])*`|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')", '', s, flags=re.S)
    big = sum(len(m.group(0)) for m in JSSTR.finditer(s) if len(m.group(0)) > 60)
    out['file_body'] += big
    out['code'] += len(s) - big
    return out


def split_call(tool, aj):
    a = json.loads(aj)
    out = collections.Counter()
    jl = len(aj)
    if tool == 'bash':
        out.update(bash_split(a.get('command') or ''))
        out['keys'] += len('{"command": ""}')
        if 'timeout' in a:
            out['timeout'] += len(', "timeout": ') + len(json.dumps(a['timeout']))
    elif tool == 'edit':
        out['cmdline'] += len(a.get('path', ''))
        for e in a.get('edits') or []:
            out['old'] += len(e.get('oldText', ''))
            out['new'] += len(e.get('newText', ''))
        if 'oldText' in a:
            out['old'] += len(a['oldText']); out['new'] += len(a.get('newText', ''))
    elif tool == 'write':
        out['cmdline'] += len(a.get('path', ''))
        out['file_body'] += len(a.get('content', ''))
    elif tool == 'read':
        out['cmdline'] += len(aj) - 12
    elif tool == 'codemode':
        out.update(code_split(a.get('code') or ''))
    else:
        out['cmdline'] += len(aj)
    # escaping/JSON framing remainder
    rawsum = sum(out.values())
    out['keys'] += max(0, jl - rawsum) if tool != 'bash' else 0
    out['json_esc'] += max(0, jl - rawsum - (out['keys'] if tool != 'bash' else 0)) if tool == 'bash' else 0
    return out


PAY = ('file_body', 'new', 'old', 'script', 'cmdline')
OVH = ('cd', 'redir', 'cap', 'sep', 'heredoc', 'boiler', 'keys', 'code', 'timeout', 'json_esc')

if __name__ == '__main__':
    agg = collections.defaultdict(collections.Counter)
    usd = collections.defaultdict(collections.Counter)
    runs = collections.Counter(); costs = collections.Counter()
    for rid, model, arm, src, cost, nt in db.execute("select id,model,arm,source,cost,turns from runs where exp not like '%direct' and source!='automationbench'"):
        k = (model, src, arm); runs[k] += 1; costs[k] += cost
        T = db.execute("select max(idx)+1 from turns where run=?", (rid,)).fetchone()[0]
        for turn, tool, aj in db.execute("select turn,tool,args_json from calls where run=?", (rid,)):
            sp = split_call(tool, aj)
            mult = P[model] * TPC * (1 + 0.25 + 0.01 * max(0, T - turn - 2))
            for c, v in sp.items():
                agg[k][c] += v
                usd[k][c] += v * mult
    for k in sorted(agg):
        n = runs[k]; c = costs[k]; a = agg[k]; u = usd[k]
        tot = sum(a.values())
        print(*k, n, 'argchars/run %d' % (tot / n), 'arg$ %.1f%% of cost' % (100 * sum(u.values()) / c))
        print('   payload: ' + ' '.join('%s %d (%.1f%%)' % (x, a[x] / n, 100 * u[x] / c) for x in PAY))
        print('   overhead:' + ' '.join('%s %d (%.2f%%)' % (x, a[x] / n, 100 * u[x] / c) for x in OVH if a[x]),
              '| total ovh %.1f%%' % (100 * sum(u[x] for x in OVH) / c))
