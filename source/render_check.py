"""In-process acceptance test of the authenticated app. No external inference."""
from pathlib import Path
import asyncio,hashlib,os,shutil,tempfile,io,wave
import httpx

VOICE='kk_KZ-issai-high.onnx'
BASE='https://huggingface.co/rhasspy/piper-voices/resolve/614fc090ceb399b07c52e6c9e4c8cc6523a44b9f/kk/kk_KZ/issai/high/'
def ensure_voice(directory=Path('models')):
    directory.mkdir(exist_ok=True)
    for name in [VOICE+'.json',VOICE]:
        expected=next(row.split()[0] for row in Path('models.sha256').read_text().splitlines() if row.endswith('models/'+name))
        dest=directory/name
        if dest.exists():
            with dest.open('rb') as src:
                if hashlib.file_digest(src,'sha256').hexdigest()!=expected:raise ValueError('hash')
            continue
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            path=Path(tmp)/'payload'
            h=hashlib.sha256()
            with httpx.stream('GET',BASE+name,timeout=60,follow_redirects=True) as r,path.open('wb') as stream:
                r.raise_for_status()
                for block in r.iter_bytes(262144):
                    if stream.tell()+len(block)>130000000:raise ValueError('length')
                    stream.write(block)
                    h.update(block)
            if h.hexdigest()!=expected:raise ValueError('hash')
            path.replace(dest)

async def check(app):
    password=os.getenv('STUDIO_PASSWORD')
    if not password:return
    result={'version':'9.2.1','ffmpeg':bool(shutil.which('ffmpeg')),'ffprobe':bool(shutil.which('ffprobe'))}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://localhost',
                                 headers={'x-studio':'1'},auth=('studio',password)) as c:
        try:
            clip=await c.get('/ERR-Star-2.mp4',headers={'Range':'bytes=0-63'})
            result['clip']=clip.status_code==206 and b'ftyp' in clip.content[:20]
            review=await c.post('/developer',json={'module':'timing'})
            result['static_review']=review.status_code==200 and review.json()['passed'] is None
            files={'scene':('frame.jpg',Path('public/ERR-Star-2.jpg').read_bytes())}
            try:
                await asyncio.to_thread(ensure_voice)
                speech=await c.post('/api/speech',json={'text':'Сәлем, Айша!','speaker':3})
                result['speech']=speech.status_code
                if speech.status_code==200:
                    with wave.open(io.BytesIO(speech.content)) as src:
                        result['samples']=src.getnframes()
                        if src.getnframes()>1000 and any(src.readframes(src.getnframes())):
                            files['audio']=('test.wav',speech.content)
            except Exception as exc:
                result['voice_error']=type(exc).__name__
            mp4=await c.post('/render',data={'config':'{"ratio":"9:16","scenes":[{"sec":2}]}'},files=files)
            result['export']=mp4.status_code
            result['mp4_bytes']=len(mp4.content) if b'ftyp' in mp4.content[:24] else 0
            result['with_voice']='audio' in files
        except Exception as exc:
            result['error']=type(exc).__name__
    return result

def verify(app):
    try:
        report=asyncio.run(check(app))
        print('Studio media check',report,flush=True)
        if report and report.get('mp4_bytes') and report.get('with_voice'):
            Path('data').mkdir(exist_ok=True)
            Path('data/.media-checked-92').touch()
    except Exception as exc:print('Studio media check failed',type(exc).__name__,flush=True)
