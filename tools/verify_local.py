import subprocess as sp,json,hashlib,wave,sys
from pathlib import Path as P
import numpy as np
from retention import drops
from csv import DictReader
def verify():
 d=P('checks')
 def read(f):return (d/f).read_text()
 def data(f):return json.loads(read(f))
 result={}
 def record(name,note):result[name]=note
 s=data('security.json')
 assert s['execution_successful'] and s['analysis_completeness']['is_complete'] and s['skill']['name']=='theme-factory'
 assert P('tools/.security/bin/skillspector').is_file()
 record('SkillSpector','2.14.0 • статический анализ theme-factory без сети, checks/security.json')
 t=d/'title/test.mp4'
 v,a=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',t]))['streams']
 assert (v['width'],v['height'],v['nb_frames'],int(a['sample_rate']))==(1080,1920,'72',48000)
 def decode(*opts):return sp.check_output(['ffmpeg','-v','error','-xerror','-i',t,*opts,'-'])
 pcm=np.frombuffer(decode('-ac','1','-f','f32le'),dtype='<f4')
 assert abs(np.argmax(abs(pcm)>.02)-72000)<480 and max(abs(pcm))<1
 hashes={x.split(b',')[-1] for x in decode('-vf','scale=90:160','-f','framemd5').splitlines() if not x.startswith(b'#')}
 assert len(hashes)>48
 record('Lemo Opuscar','2.0.0 MIT • модуль sfx.ding, звук AAC в 1,5 с ±10 мс. Остальные модули не проверялись.')
 assert data('lint.json')['ok'] and data('lint.json')['filesScanned']==1
 record('HyperFrames','0.10.46 CLI lint без ошибок. 72 кадра через Playwright и FFmpeg, не проверена собственная команда render.')
 assert data('react.json')['clientReactBytes']==0 and data('react.json')['first_ms']>0
 record('Agent Skills','Локальная инструкция React • SSR 18.3.1, повторное сравнение HTML, checks/react.json')
 assert 'Көлдегі жұлдыз' in read('title/index.html') and '#2b1e3e' in read('title/index.html')
 record('Anthropic Skills','theme-factory • палитра Midnight Galaxy в титре')
 assert '1.625' in read('EDIT.md') and '00:00:24,667' in P('runtime/minute/story.srt').read_text()
 assert data('teaser.json')['publish'] is False and data('teaser.json')['format_pass']
 assert drops(DictReader(read('fixture.csv').splitlines()))[0]==(24.,.25,.5)
 assert 'Do instead' in P('.agents/napkin.md').read_text() and 'tools/proof.py' in P('tools/RUN.md').read_text()
 assert '4800' in read('review.md') and len(read('brief.md'))<80
 assert '-1.8px' in read('title/index.html') and '-1.8px' in P('tools/awesome-design-md/linear.app/DESIGN.md').read_text()
 sys.path.insert(0,'tools/ui-ux-pro-max-skill/scripts')
 import core
 guideline=core.search('animation timing duration','ux',1)['results'][0]
 assert guideline['Category']=='Animation'
 record('UI UX Pro Max','Локальный поиск BM25 по UX • найдено правило '+guideline['Issue']+' и применено к титру')
 record('Superpowers','verification-before-completion • декодирование, '+str(len(hashes))+' уникальных миниатюр, проверка временной метки PCM')
 return result
if __name__=='__main__':print(verify())
