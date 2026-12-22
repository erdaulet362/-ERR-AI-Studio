"""Explicitly selected free-tier media adapters. Never forward Gemini credentials to images."""
import base64, io, threading, time, wave
from urllib.parse import quote
import httpx
from PIL import Image
from fastapi import HTTPException

TTS_MODEL = 'gemini-3.8-flash-lite-tts'
VOICES = ('Kore', 'Puck', 'Charon', 'Zephyr')
GOOGLE = 'https://generativelanguage.googleapis.com/v1beta/openai'
CLASSIC = 'https://image.pollinations.ai/prompt/'
_image_lock = threading.Lock()
_image_next = 0.0

def enabled_tts(router, status):
    return router.url == GOOGLE and bool(router.key) and TTS_MODEL in status.get('catalog', [])

def provider_error(code):
    return HTTPException(429 if code == 429 else 502,
        {429:'quota',401:'invalid_key',403:'denied',402:'billing_blocked',404:'route'}.get(code,'media_provider'))

def speech(router, text, voice='Kore', client=httpx):
    if not enabled_tts(router, router.status()):
        raise HTTPException(503,'tts_not_available')
    if voice not in VOICES:
        raise HTTPException(422,'voice')
    try:
        response=client.post('https://generativelanguage.googleapis.com/v1beta/interactions',
            headers={'x-goog-api-key':router.key},
            json={'model':TTS_MODEL,'input':[{'type':'user_input','content':[{'type':'text','text':text}]}],
                  'response_format':{'type':'audio','mime_type':'audio/wav'},
                  'generation_config':{'speech_config':[{'voice':voice}]}},
            follow_redirects=False,timeout=httpx.Timeout(100,connect=12))
        if response.status_code != 200: raise provider_error(response.status_code)
        blocks=[b for s in response.json()['steps'] if s.get('type')=='model_output'
                for b in s.get('content',[]) if b.get('type')=='audio']
        raw=blocks[-1]['data']
        if len(raw)>16_000_000: raise ValueError()
        data=base64.b64decode(raw,validate=True)
        with wave.open(io.BytesIO(data),'rb') as w:
            if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,24000) or not 0<w.getnframes()<=24000*180:
                raise ValueError()
            if len(w.readframes(w.getnframes()))!=w.getnframes()*2: raise ValueError()
        return data
    except HTTPException: raise
    except (httpx.HTTPError,ValueError,KeyError,TypeError,IndexError,wave.Error,EOFError):
        raise HTTPException(502,'tts_response') from None

def image(prompt, ratio='16:9', client=httpx):
    global _image_next
    if ratio not in ('16:9','9:16','1:1'): raise HTTPException(422,'ratio')
    if not _image_lock.acquire(False): raise HTTPException(429,'image_cooldown')
    try:
        if time.monotonic()<_image_next: raise HTTPException(429,'image_cooldown')
        _image_next=time.monotonic()+46
        w,h={'16:9':(768,432),'9:16':(432,768),'1:1':(768,768)}[ratio]
        with client.stream('GET',CLASSIC+quote(prompt,safe=''),params={'width':w,'height':h},
                           follow_redirects=False,timeout=httpx.Timeout(75,connect=12)) as r:
            if r.status_code!=200: raise provider_error(r.status_code)
            if not r.headers.get('content-type','').startswith('image/'): raise ValueError()
            b=bytearray()
            for chunk in r.iter_bytes():
                b.extend(chunk)
                if len(b)>8_000_000: raise ValueError()
        with Image.open(io.BytesIO(b),formats=['JPEG','PNG','WEBP']) as im:
            if im.width*im.height>2_000_000: raise ValueError()
            out=io.BytesIO()
            im.convert('RGB').save(out,format='PNG')
        return out.getvalue()
    except HTTPException: raise
    except (httpx.HTTPError,ValueError,OSError,Image.DecompressionBombError):
        raise HTTPException(502,'image_response') from None
    finally:_image_lock.release()
