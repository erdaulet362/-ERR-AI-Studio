"""One explicit free-tier production smoke test of an already deployed V13/V14.
No provider secrets, no project writes, no retries, no logs containing credentials.
Run only after verifying the Google project uses Free Tier with billing disabled.
"""
import argparse
import getpass
import io
import json
import os
import subprocess
import tempfile
import wave
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from PIL import Image

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm-free-tier', action='store_true')
    parser.add_argument('--url', default='https://err-ai-studio.onrender.com')
    args=parser.parse_args()
    if not args.confirm_free_tier:
        parser.error('Confirm the actual Google Free Tier and disabled billing first')
    url=args.url.rstrip('/')
    parsed=urlsplit(url)
    if (parsed.scheme,parsed.hostname,parsed.path,parsed.port)!=('https','err-ai-studio.onrender.com','',None) or parsed.username or parsed.password or parsed.query or parsed.fragment:
        parser.error('Use the existing HTTPS Studio domain')
    password=os.getenv('STUDIO_PASSWORD') or getpass.getpass('Studio password: ')
    if not password:
        parser.error('Studio password required')
    with httpx.Client(base_url=url,auth=('studio',password),headers={'x-studio':'1'},timeout=httpx.Timeout(180,connect=20),follow_redirects=False) as c:
        def checked(response,stage):
            if response.status_code!=200:
                raise RuntimeError(f'{stage} HTTP {response.status_code}')
            return response
        health=checked(c.get('/healthz'),'health').json()
        if health.get('version') not in ('13.0','14.0'):raise RuntimeError('Expected version 13.0 or 14.0')
        status=checked(c.get('/api/status',params={'refresh':'true'}),'model catalog').json()
        chat='gemini-3.5-flash-lite'
        if chat not in status.get('models',[[]])[0] or not status.get('free_media',{}).get('tts') or not status.get('video'):
            raise RuntimeError('Required approved model or FFmpeg missing')
        # Only one small request per provider. No paid fallback is added.
        reply=checked(c.post('/api/script',json={'text':'Бос сахнада көк текше. Бір қысқа сынақ көрінісі.','mode':'script','model':chat,'lang':'kk'}),'Gemini chat').json()
        if not isinstance(reply.get('text'),str) or not reply['text'].strip():raise RuntimeError('Empty script')
        img=checked(c.post('/api/free-image',json={'text':'A single blue cube on a neutral studio background, original test image','ratio':'9:16'}),'Sana')
        with Image.open(io.BytesIO(img.content)) as picture:
            picture.verify()
        audio=checked(c.post('/api/free-speech',json={'text':'Сәлем, бұл дыбыс сынағы.','voice':'Kore','free_tier':True}),'Gemini TTS')
        with wave.open(io.BytesIO(audio.content)) as w:
            assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,24000)
            duration=w.getnframes()/w.getframerate()
            assert 0<duration<=30
            assert any(w.readframes(w.getnframes()))
        seconds=max(3,int(duration)+1)
        config={'ratio':'9:16','fps':24,'resolution':'720p','quality':26,'mbps':3,'scenes':[{'sec':seconds,'zoom':True,'cues':[{'text':'Сәлем, бұл дыбыс сынағы.','start':0,'end':duration}]}]}
        mp4=checked(c.post('/render',data={'config':json.dumps(config)},files=[('scene',('image.png',img.content,'image/png')),('audio',('voice.wav',audio.content,'audio/wav'))]),'FFmpeg')
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'smoke.mp4';f.write_bytes(mp4.content)
            streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',f]))['streams']
            video=next(v for v in streams if v['codec_type']=='video')
            sound=next(v for v in streams if v['codec_type']=='audio')
            assert (video['width'],video['height'])==(720,1280) and sound['codec_name']=='aac'
            assert abs(float(video['duration'])-seconds)<.2
            subprocess.run(['ffmpeg','-v','error','-xerror','-threads','1','-i',f,'-f','null','-'],check=True,timeout=60)
        print(f'VERIFIED Studio, chat, image, KK TTS, subtitles, 720p MP4 ({seconds}s), full decode')
if __name__=='__main__':
    try: main()
    except (httpx.HTTPError,RuntimeError,AssertionError,ValueError,KeyError,OSError,wave.Error) as e:
        # Never output exception text from httpx or parsing a provider response.
        print('BLOCKED:',str(e) if isinstance(e,RuntimeError) else type(e).__name__)
        raise SystemExit(1) from None
