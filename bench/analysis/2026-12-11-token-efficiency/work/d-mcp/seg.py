import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from lib import *
START=re.compile(r'^(success: |\{"success"|error: |\{"error")')
def segments(res):
    """split a shell result into (prefix_noise, [segment text]) by top-level 'success:' lines"""
    lines=(res or '').split('\n'); segs=[]; cur=None; noise=[]
    for l in lines:
        if START.match(l):
            cur=[l]; segs.append(cur)
        elif cur is not None and (l.startswith(' ') or re.match(r'^[A-Za-z_"][\w ."|\[\]{},-]*(\[\d+\])?(\{[^}]*\})?( \(every[^)]*\))?:( |$)',l)):
            cur.append(l)
        else:
            noise.append(l); cur=None if not l.strip() else cur
    return ['\n'.join(s) for s in segs],noise
def topkeys(seg):
    return [re.match(r'^("?[\w ]+"?)',l).group(1) for l in seg.split('\n') if l and not l.startswith(' ') and re.match(r'^("?[\w ]+"?)',l)]
