import sys,io,wave,threading
sys.path.insert(0,'vendor')
from functools import lru_cache
from piper_tts import PiperVoice,SynthesisConfig
lock=threading.Lock()
@lru_cache(maxsize=1)
def engine():
    return PiperVoice.load('models/kk_KZ-issai-high.onnx')
def speak(text,speaker=3,speed=1):
    data=io.BytesIO()
    with lock, wave.open(data,'wb') as w:
        engine().synthesize_wav(text,w,SynthesisConfig(speaker_id=int(speaker),length_scale=1/float(speed)))
    return data.getvalue()
