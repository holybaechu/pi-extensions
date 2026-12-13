# Arm behaviours: MCP invocations per call, result chars per invocation (static count of call sites in code; loops counted once), filtering in code, discovery cost
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from dup import *
R=runs(c)
for model in ['opus','sonnet']:
    print('=====',model)
    for arm,e2 in [('candidate',None),('default',0),('codemode',0),('direct',1)]:
        rs=[r for r in R if r['model']==model and r['arm']==arm and (e2 is None or r['exp'].endswith('direct')==bool(e2))]
        tot=sum(r['cost'] for r in rs); n=len(rs)
        sites=0; mcpcalls=0; rchars=0; filt=0; loops=0; esc=0; disc=0; disccost=0; truncw=0; nw=0; turns=sum(r['turns'] for r in rs)
        for r in rs:
            T,C=percall(r)
            for x in C:
                cmd=x['cmd'] or ''; lab=plabel(x,arm)
                if arm=='candidate': s=len(re.findall(r'shellmode\s+(?:--json\s+)?(?:zapier|"?\$\w+"?)\s',cmd)); 
                elif arm=='direct': s=1 if x['tool'].startswith('mcp__') else 0
                else: s=len(re.findall(r'tools\.mcp__zapier__\w+\s*\(',cmd))
                if s: mcpcalls+=1; sites+=s; rchars+=x['result_chars']
                if s and re.search(r'\bfor\b|\.map\(|forEach|Promise\.all',cmd): loops+=1
                if s and re.search(r'\.filter\(|\.slice\(|\.map\(\s*\w+\s*=>\s*[\w.]+\s*\)|\|\s*(grep|jq|head|cut|awk)|select\(',cmd): filt+=1
                if '\\"' in (x['result'] or '')[:3000]: esc+=x['rcost']
                if lab.startswith('disc'): disc+=1; disccost+=x['ocost']+x['rcost']+x['reqcost']
                if lab=='write':
                    nw+=1
                    if re.search(r'\.slice\(|\|\s*head|>/dev/null|>\s*/dev/null|\.success|\.id\b|\|\s*grep',cmd): truncw+=1
        print('%-9s $/run %.4f turns/run %.1f  tool calls w/ MCP %.1f/run, MCP call sites %.1f/run, result chars per MCP-call %.0f, loops %.0f%%, filtered/projected %.0f%%, escaped-JSON result cost %.1f%%, discovery calls %.2f/run cost %.1f%%, write calls trimming own output %d/%d'%(arm,tot/n,turns/n,mcpcalls/n,sites/n,rchars/max(1,mcpcalls),100*loops/max(1,mcpcalls),100*filt/max(1,mcpcalls),100*esc/tot,disc/n,100*disccost/tot,truncw,nw))
