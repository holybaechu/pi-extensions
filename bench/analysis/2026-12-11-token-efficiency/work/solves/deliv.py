import tarfile,sqlite3,sys,io
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def deliverables(id):
  d=db.execute("select trial_dir from runs where id=?",(id,)).fetchone()[0]
  t=tarfile.open(d+'/verifier/judge-input.tar')
  out={}
  for m in t.getmembers():
    if m.isfile() and '/output/' in '/'+m.name:
      out[m.name]=t.extractfile(m).read().decode('utf-8','replace')
  return out
if __name__=='__main__':
  pat=sys.argv[2] if len(sys.argv)>2 else None
  for id in sys.argv[1].split(','):
    for n,txt in deliverables(int(id)).items():
      print('=====',id,n,len(txt))
      if pat:
        for l in txt.split('\n'):
          if any(p.lower() in l.lower() for p in pat.split('|')): print('  ',l[:400])
      else: print(txt[:6000])
