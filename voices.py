import sys,io,wave,threading
sys.path.insert(0,'vendor')
from functools import lru_cache
from piper_tts import PiperVoice,SynthesisConfig
lock=threading.Lock()
@lru_cache(maxsize=1)
def engine():
    import os
    path='models/kk_KZ-issai-high.onnx'
    if not os.getenv('RENDER'):return PiperVoice.load(path)
    import json,onnxruntime as ort
    from piper_tts.config import PiperConfig
    options=ort.SessionOptions()
    options.intra_op_num_threads=options.inter_op_num_threads=1
    options.enable_cpu_mem_arena=options.enable_mem_pattern=False
    options.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    options.add_session_config_entry('session.disable_prepacking','1')
    with open(path+'.json') as f:config=PiperConfig.from_dict(json.load(f))
    return PiperVoice(config=config,session=ort.InferenceSession(path,sess_options=options,providers=['CPUExecutionProvider']))
def speak(text,speaker=3,speed=1):
    data=io.BytesIO()
    with lock, wave.open(data,'wb') as w:
        engine().synthesize_wav(text,w,SynthesisConfig(speaker_id=int(speaker),length_scale=1/float(speed)))
    return data.getvalue()

@lru_cache(maxsize=1)
def aligned_engine():
    return PiperVoice.load('models/kk_KZ-issai-high.onnx',include_alignments=True)

def performance(text,speaker,speed):
    from importlib.util import find_spec
    if not find_spec('onnx'):return speak(text,speaker,speed),[]
    data=io.BytesIO()
    with lock,wave.open(data,'wb') as w:
        config=SynthesisConfig(speaker_id=int(speaker),length_scale=1/float(speed),
            noise_scale=.56,noise_w_scale=.60,sentence_silence=.115)
        phones=aligned_engine().synthesize_wav(text,w,config,include_alignments=True)
    return data.getvalue(),[(a.phoneme,int(a.num_samples)) for a in phones or ()]
