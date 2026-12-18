import sys,json,hashlib
from pathlib import Path
base=Path(__file__).resolve().parent
def search(name,term):
 item=json.loads((base/'refs.lock').read_text())[name]
 d=base/item['repo'].split('/')[-1]
 hits=[]
 for f,h in item['files'].items():
  data=(d/f).read_bytes()
  if hashlib.sha256(data).hexdigest()!=h:raise ValueError(f)
  if f.endswith(('.md','.csv')):
   for n,line in enumerate(data.decode().splitlines(),1):
    if term.lower() in line.lower():hits.append((f,n,line[:150]))
 return hits
if __name__=='__main__':
 for hit in search(*sys.argv[1:]):print(hit)
