"""Targeted editing and layout tests on the actual master transcript and title card."""
from pathlib import Path as P
import json,re,subprocess as sp
def check():
 from runbook import merge
 import tempfile
 with tempfile.TemporaryDirectory() as t:
  path=P(t)/'qa.json'
  for i in range(12):merge(path,'qa',str(i),i,'repeat','check')
  group=merge(path,'qa','3',20,'flaw','repair')['qa']
  assert len(group)==10 and list(group)[0]=='3' and '0' not in group
 assert 'Do instead' in P('.agents/napkin.md').read_text()
 root=P('checks')
 h=(root/'title/index.html').read_text()
 assert 'letter-spacing:-1.8px' in h
 doc=(root/'EDIT.md').read_text()
 cues=P('runtime/minute/story.srt').read_text().strip().split('\n\n')
 def ms(s):
  a,b,c,d=map(int,re.split('[:,]',s))
  return ((60*a+b)*60+c)*1000+d
 times=[list(map(ms,c.splitlines()[1].split(' --> '))) for c in cues]
 gap=times[6][0]-times[5][1]
 assert gap==1625 and f'{gap/1000:.3f}' in doc
 for i in (4,6,8):assert f'{times[i][0]/1000:.3f}' in doc
 final=doc.split('**  \n')[1].split('\n')[0]
 raw=json.loads((root/'teaser.json').read_text())['draft']
 assert 'be rescued' in raw and 'you rescue' in final and len(final)<len(raw)
 assert all(w not in doc.split('## The cut')[0].lower() for w in ['alex','jamie','reflection','firefly'])
 assert final.endswith('?') and len(final)<60
 return gap
if __name__=='__main__':print(check())
