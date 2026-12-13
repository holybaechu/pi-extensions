import re,json
from load import *
TESTP=re.compile(r"(^|/)(tests?|__tests__|spec|src/test)/|(^|/)test_[\w]*\.py$|_test\.(py|go|rs)$|\.(spec|test)\.[cm]?[jt]sx?$|Tests?\.java$|(^|/)Test\w*\.java$|tests?\.rs$")
def writes(cmd):
    """paths a bash command writes (heuristic)"""
    out=[]
    for line in cmd.split('\n'):
        if not re.search(r"\b(cat|head|tail|echo|printf)\b",line): continue
        for m in re.finditer(r"(?<![0-9&<>=])>>?\s*([^\s;&|<>()]+)",line):
            pth=m.group(1).strip("'\"")
            if pth.startswith('/dev') or pth.startswith('&') or not re.search(r"\.\w+$",pth): continue
            out.append(pth)
    for m in re.finditer(r"\btee\s+(?:-a\s+)?([^\s;&|]+)",cmd): out.append(m.group(1))
    for m in re.finditer(r"open\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"][wa]",cmd): out.append(m.group(1))
    for m in re.finditer(r"Path\(\s*['\"]([^'\"]+)['\"]\s*\)\.write_text",cmd): out.append(m.group(1))
    for m in re.finditer(r"\b(\w+)\s*=\s*(?:Path\()?['\"]([^'\"\n]+\.\w+)['\"]",cmd):
        v=m.group(1)
        if re.search(r"open\(\s*%s\s*,\s*['\"][wa]"%v,cmd) or re.search(r"\b%s\.write_text"%v,cmd): out.append(m.group(2))
    for m in re.finditer(r"\bsed\s+-i\S*\s+(?:-e\s+)?(?:'[^']*'|\"[^\"]*\")\s+([^\s;&|]+)",cmd): out.append(m.group(1))
    return [o.strip("'\"") for o in out]
def iswrite_test(p): return bool(TESTP.search(p)) and not p.startswith('/tmp')
def call_writes(cl):
    if cl['tool'] in ('edit','write'):
        a=json.loads(cl['args'] or '{}'); return [a.get('path') or a.get('file_path') or '']
    if cl['tool']=='codemode':
        return re.findall(r"tools\.(?:edit|write)\(\{\s*path:\s*['\"`]([^'\"`]+)",cl['cmd'] or '')
    return writes(cl['cmd'] or '')
def ccat(cl):
    """call category for SWE"""
    cmd=cl['cmd'] or ''
    ws=call_writes(cl)
    if cl['tool']=='codemode': return 'codemode'
    if ws:
        src=[w for w in ws if not iswrite_test(w) and not w.startswith('/tmp') and '.changeset' not in w and 'CHANGELOG' not in w.upper()]
        tst=[w for w in ws if iswrite_test(w)]
        if src: return 'src'
        if tst: return 'testw'
        if any('.changeset' in w or 'CHANGELOG' in w.upper() for w in ws): return 'chlog'
        return 'tmpw'
    if cl['tool']=='read': return 'read'
    if re.search(r"git stash",cmd): return 'stash'
    if re.search(r"\b(pytest|vitest|jest|go test|cargo (test|nextest)|mvn|mvnw|gradle|unittest|npx vitest|pnpm .*test|npm test|bun test)\b",cmd): return 'test'
    if re.search(r"\b(go (build|vet)|cargo (build|check|clippy|fmt)|tsc|ruff|eslint|oxlint|prettier|gofmt|golangci|oxfmt|fmt)\b",cmd): return 'lint'
    if re.search(r"git (diff|status|show)",cmd): return 'git'
    return 'look'
