"""Persist recurring incidents, merge repeats and keep ten priorities per area."""
from pathlib import Path
import json,tempfile
def merge(path,area,key,rank,problem,action):
 if not all(s.strip() and '\n' not in s for s in [area,key,problem,action]) or not isinstance(rank,int):raise ValueError
 db=json.loads(path.read_text()) if path.exists() else {}
 group=db.setdefault(area,{})
 group[key]=dict(rank=rank,problem=problem,action=action)
 db[area]=dict(sorted(group.items(),key=lambda x:(-x[1]['rank'],x[0]))[:10])
 for f,content in [(path,json.dumps(db,ensure_ascii=False,indent=2)),(path.with_suffix('.md'),'# Napkin Runbook\n'+''.join('## '+k+'\n'+''.join(f"{i}. {r['problem']} Do instead — {r['action']}\n" for i,r in enumerate(v.values(),1)) for k,v in db.items()))]:
  tmp=f.with_suffix(f.suffix+'.new')
  tmp.write_text(content)
  tmp.replace(f)
 return db
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as t:
  f=Path(t)/'test.json'
  for i in range(12):merge(f,'qa',str(i),i,'repeat','check')
  a=merge(f,'qa','3',20,'flaw','repair')['qa']
  assert len(a)==10 and list(a)[0]=='3' and '0' not in a
 f=Path('.agents/napkin.json')
 for k,r,p,a in [('audio',10,'Звук длиннее остатка кадра.','Ограничить по числу оставшихся отсчётов и свести хвост к нулю, tools/proof.py.'),('facts',20,'Формат вопроса не гарантирует факты.','Сверить имена с story.json, запретить автопубликацию, tools/teaser.py.'),('browser',5,'Локальная навигация недоступна.','Проверять собственную разметку автономно без переходов.')]:
  merge(f,'Проверки',k,r,p,a)
