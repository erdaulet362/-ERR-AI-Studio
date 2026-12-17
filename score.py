"""Original bell and plucked-string miniature. No samples."""
import sys
sys.path.insert(0,'vendor')
import wave,io,math
import numpy as np
from pathlib import Path
from voices import speak
import sfx
RATE=48000
def samples(data):
    with wave.open(io.BytesIO(data)) as src:
        a=np.frombuffer(src.readframes(src.getnframes()),'<i2').astype(float)/32768
        speed=src.getframerate()/RATE
        a=np.interp(np.arange(0,len(a)-1,speed),np.arange(len(a)),a)
    return a
def sound(story,folder,step=lambda *a:None):
    import hashlib
    starts=[0];tracks=[];fps=24;sub=[]
    def stamp(f):
        n=round(1000*f/fps)
        return f'00:{n//60000:02d}:{n//1000%60:02d},{n%1000:03d}'
    for i,(who,line) in enumerate(story['lines']):
        speaker=story['voices'][who];speed=story.get('speed',1)
        cache=folder/(hashlib.sha256(f'{speaker}|{speed}|{line}'.encode()).hexdigest()+'.wav')
        step('speech',i)
        if not cache.is_file():
            data=speak(line,speaker,speed)
            cache.with_suffix('.tmp').write_bytes(data)
            cache.with_suffix('.tmp').replace(cache)
        a=samples(cache.read_bytes())
        a=a*(.76/max(.05,np.max(np.abs(a))))
        frames=math.ceil(len(a)*fps/RATE)+10+(14 if i==len(story['lines'])-1 else 0)
        sub.append(f"{i+1}\n{stamp(starts[-1]+3)} --> {stamp(starts[-1]+frames-3)}\n{line}\n")
        tracks.append(a)
        starts.append(starts[-1]+frames)
    if starts[-1]>fps*125:raise ValueError('duration')
    n=starts[-1]*2000
    audio=np.zeros(n)
    def mix(x,start,gain):
        a=x[:n-start];audio[start:start+len(a)]+=gain*a
    melody=[76,79,83,81,79,74,71,74,72,76,79,83,81,76,74,71,69,72,76,79,78,74,71,69,67,71,74,78,76,74,71,67]
    t=np.arange(RATE*2)/RATE
    for j,b in enumerate(range(0,n,24000)):
        note=melody[j%len(melody)]
        for pitch,amp,tau in [(note,.039,.37),( [52,48,45,43][j//8%4],.04,.94)]:
            if pitch<60 and j%4:continue
            phase=2*math.pi*440*2**((pitch-69)/12)*t
            mix((np.sin(phase)+.23*np.sin(phase*2.003)+.07*np.sin(phase*3))*np.minimum(1,t*85)*np.exp(-t/tau),b,amp)
    audio[-RATE:]*=np.linspace(1,0,RATE)
    for i,a in enumerate(tracks):
        b=starts[i]*2000
        if i in [0,6,7,10]:mix(sfx.ding(),b,.105)
        if i in [2,4,5]:mix(sfx.pop(),b,.115)
        audio[b:b+len(a)]*=.64
        mix(a,b+8000,1)
    with wave.open(str(folder/'audio.wav'),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE',''))
        f.writeframes((np.clip(audio,-.96,.96)*32767).astype('<i2').tobytes())
    (folder/'story.srt').write_text('\n'.join(sub))
    (folder/'story.vtt').write_text('WEBVTT\n\n'+'\n'.join(x.replace(',','.',2) for x in sub))
    return starts,audio
