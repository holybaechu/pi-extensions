import sqlite3,re,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(5,0.2),'sonnet':(2.5,0.1)}
EH=re.compile(r'^(Message-I[Dd]|Content-Type|MIME-Version|Content-Transfer-Encoding|Content-Disposition|X-[\w-]+|Received|Return-Path|DKIM-Signature|In-Reply-To|References|Thread-[\w-]+|Importance|Content-ID|\s+boundary=|\s+charset=|--[=_\w-]{6,}(--)?)\s*[:=]?',re.I)
ICS=re.compile(r'^(BEGIN|END|UID|DTSTAMP|PRODID|VERSION|CALSCALE|METHOD|SEQUENCE|STATUS|TRANSP|CLASS|CREATED|LAST-MODIFIED)[:;]')
TAG=re.compile(r'<[^>]{1,300}>')
STY=re.compile(r'<style.*?</style>|<script.*?</script>',re.S|re.I)
for model in ['opus','sonnet']:
  for arm in ['candidate','default']:
    runs=c.execute("select id,turns,cost from runs where model=? and source='shellbench' and arm=? and exp not like '%direct'",(model,arm)).fetchall()
    tot=sum(r[2] for r in runs); a=collections.Counter()
    for rid,turns,cost in runs:
      for t,res in c.execute("select turn,result from calls where run=?",(rid,)):
        if not res: continue
        k=(P[model][0]+P[model][1]*max(0,turns-t-2))/1e6/2.2
        st=sum(len(m) for m in STY.findall(res)); a['style']+=st*k
        r2=STY.sub('',res)
        tg=sum(len(m) for m in TAG.findall(r2) if not re.match(r'<[\w.+-]+@',m)); a['tags']+=tg*k
        for l in res.split('\n'):
          if EH.match(l): a['emlhdr']+=(len(l)+1)*k
          elif ICS.match(l): a['ics']+=(len(l)+1)*k
          else:
            m=re.match(r'^( {2,})["{\[\]}]',l)
            if m: a['jsonindent']+=len(m.group(1))*k
    print(model,arm,{x:f"{v/tot*100:.2f}%" for x,v in a.items()},f"sum {sum(a.values())/tot*100:.2f}%")
