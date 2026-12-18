"""Original bell and plucked-string miniature. No samples."""
import sys
sys.path.insert(0,'vendor')
import wave,io,math
import numpy as np
from pathlib import Path
from voices import performance
from timing import visemes
import json,importlib.util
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
    poses=[];starts=[0];tracks=[];fps=24;sub=[]
    def stamp(f):
        n=round(1000*f/fps)
        return f'00:{n//60000:02d}:{n//1000%60:02d},{n%1000:03d}'
    for i,(who,line) in enumerate(story['lines']):
        speaker=story['voices'][who];speed=story.get('speed',1)
        speed*=([.95,1.04,.94,1.02,1.05,.88,.93,.94,.98,.90,1.01]+[1.0]*5)[i]
        variant='aligned' if importlib.util.find_spec('onnx') else 'basic'
        cache=folder/(hashlib.sha256(f'v2|{variant}|{speaker}|{speed}|{line}'.encode()).hexdigest()+'.wav')
        step('speech',i)
        meta=cache.with_suffix('.json')
        def read_pair():
            raw=cache.read_bytes()
            header=json.loads(meta.read_text())
            if not isinstance(header,dict) or header.get("sha")!=hashlib.sha256(raw).hexdigest():
                raise ValueError("unpaired voice cache")
            return samples(raw),header["phones"]
        try:
            a,phones=read_pair()
        except (FileNotFoundError,KeyError,ValueError,wave.Error,EOFError):
            import tempfile
            data,phones=performance(line,speaker,speed)
            a=samples(data)
            if not np.isfinite(a).all() or len(a)<RATE*.15 or np.max(abs(a))<.02:raise ValueError('silent speech')
            for dest,payload in [(cache,data),(meta,json.dumps(dict(sha=hashlib.sha256(data).hexdigest(),phones=phones)).encode())]:
                with tempfile.NamedTemporaryFile(dir=folder,delete=False) as f:
                    f.write(payload)
                Path(f.name).replace(dest)
        a=a*(.76/max(.05,np.max(np.abs(a))))
        frames=math.ceil(len(a)*fps/RATE)+10+(14 if i==len(story['lines'])-1 else 0)
        holds=story.get('holds',[0]*len(story['lines']))
        if len(holds)!=len(story['lines']) or not all(type(n)==int and 0<=n<=60 for n in holds):raise ValueError("holds")
        frames+=holds[i]
        with wave.open(str(cache)) as f:
            poses.append(visemes(phones,f.getnframes(),f.getframerate(),frames))
        if not np.isfinite(a).all() or len(a)<RATE*.15 or np.max(abs(a))<.02:raise ValueError('silent speech')
        sub.append(f"{i+1}\n{stamp(starts[-1]+3)} --> {stamp(starts[-1]+frames-3-holds[i])}\n{line}\n")
        tracks.append(a)
        starts.append(starts[-1]+frames)
    if starts[-1]>fps*125:raise ValueError('duration')
    n=starts[-1]*2000
    audio=np.zeros(n)
    def mix(x,start,gain):
        a=x[:n-start];audio[start:start+len(a)]+=gain*a
    # Original score, slow arpeggios with a suspended bridge, then resolution.
    chords=[(50,57,64,66),(47,54,62,69),(43,50,59,66),(45,52,62,64),(40,47,55,62),
            (43,50,57,59),(45,52,61,66),(47,54,62,69),(43,50,59,62),(45,52,61,64),(38,50,57,66)]
    for i,a in enumerate(tracks):
        b=starts[i]*2000
        length=(starts[i+1]-starts[i])/fps
        chord=chords[min(i,10)]
        for k,note in enumerate(chord):
            t=np.arange(int((length+1)*RATE))/RATE
            phase=2*math.pi*440*2**((note-69)/12)*t
            env=(1-np.exp(-t*4))*np.clip((length+.85-t)/1.25,0,1)**2
            pad=(np.sin(phase)+.42*np.sin(phase*1.002)+.16*np.sin(phase*2))*env
            mix(pad,b+k*4800,(.010 if i in (4,5) else .016)*story.get('music',1))
        if i in (0,2,6,8,10):
            t=np.arange(RATE*2)/RATE
            for k,note in enumerate(chord[2:]):
                p=2*math.pi*440*2**((note+12-69)/12)*t
                mix((np.sin(p)+.22*np.sin(2.01*p))*np.exp(-3*t)*np.minimum(1,t*125),
                    b+int((length*.67+k*.22)*RATE),.035*story.get('music',1))
    for i,a in enumerate(tracks):
        b=starts[i]*2000
        # Smooth 6 dB dialogue ducking and timed foley.
        audio[b:b+8000]*=np.linspace(1,.50,8000)
        at=b+8000;end=at+len(a)
        audio[at:end]*=.50
        tail=min(11000,len(audio)-end)
        audio[end:end+tail]*=np.linspace(.50,1,tail)
        if i in (0,6,10):mix(sfx.ding(),b,.065*story.get('effects',1))
        if i in (3,4):
            for k in range(3):mix(sfx.pop()[::1+k],b+k*5500,.09*story.get('effects',1))
        mix(a,at,story.get('dialogue',1))
    audio[-RATE:]*=np.linspace(1,0,RATE)
    audio*=min(1,.94/max(np.max(abs(audio)),.01))
    (folder/'poses.json').write_text(json.dumps(poses))
    with wave.open(str(folder/'audio.wav'),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE',''))
        f.writeframes((np.clip(audio,-.96,.96)*32767).astype('<i2').tobytes())
    (folder/'story.srt').write_text('\n'.join(sub))
    (folder/'story.vtt').write_text('WEBVTT\n\n'+'\n'.join(x.replace(',','.',2) for x in sub))
    return starts,audio,poses
