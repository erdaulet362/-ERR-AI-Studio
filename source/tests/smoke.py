"""Run against the private local server. Only local models, no keys."""
import json, pathlib, subprocess
import httpx
root=pathlib.Path(__file__).resolve().parents[1]
output=root/'tests'/'output'
output.mkdir(exist_ok=True)
c=httpx.Client(base_url='http://127.0.0.1:3000',headers={'x-studio':'1'},timeout=180)
assert c.get('/').is_success
assert c.get('/short.mp4',headers={'Range':'bytes=0-99'}).status_code==206
text='Сәлем, достар! Бүгін біз тауға саяхат жасаймыз.'
voice=c.post('/api/speech',json={'text':text,'speaker':3}).raise_for_status().content
assert voice[:4]==b'RIFF'
cfg={'effect':'pop','scenes':[{'sec':1,'zoom':True,'focus':71,'caption':'Сәлем, достар!'}, {'sec':3,'zoom':True,'caption':'Бүгін біз тауға саяхат жасаймыз.'}]}
files=[('scene',('img',(root/'public'/f'{x}.webp').read_bytes())) for x in ['card0','hero']]+[('audio',('voice.wav',voice))]
for ratio,w,h in [('9:16',1080,1920),('16:9',1920,1080)]:
 cfg['ratio']=ratio
 r=c.post('/render',data={'config':json.dumps(cfg)},files=files).raise_for_status()
 path=output/f'{w}.mp4'
 path.write_bytes(r.content)
 data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
 v,a=data['streams']
 assert (v['width'],v['height'],v['codec_name'],a['codec_name'])==(w,h,'h264','aac')
 assert abs(float(v['duration'])-float(a['duration']))<.05
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',path,'-f','null','-'],check=True)
 print(path.name, 'OK')
