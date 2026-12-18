import os,json,wave,subprocess as sp,hashlib,shutil
from pathlib import Path
os.environ['RENDER']='1'
import score, cartoon
d=Path('minute');d.mkdir(exist_ok=True)
story=json.load(open('../source/story.json'))
story['lines'] += [[1,'Айша, ал мына кішкентай жұлдыз қайдан шықты?'],[0,'Ол жұлдыз емес, Томпи. Қарашы, ұшып барады!'],[1,'Жарқырауық қоңыз екен ғой! Қайырлы түн, кішкентай досым!']]
for p in Path('probe').glob('????????????????????????????????????????????????????????????????.*'):
 if not (d/p.name).exists():shutil.copy(p,d/p.name)
(d/'story.json').write_text(json.dumps(story,ensure_ascii=False,indent=2))
import math
from PIL import ImageDraw
starts,_,_=score.sound(story,d)
weights=[12,9,13,12,21,33,12,18,16,12,22,16,15,26]
extra=1440-starts[-1]
assert 0<=extra<=420
hold=[round(extra*sum(weights[:i])/sum(weights)) for i in range(15)]
story['holds']=[b-a for a,b in zip(hold,hold[1:])]
(d/'story.json').write_text(json.dumps(story,ensure_ascii=False,indent=2))
original=cartoon.frame
def shot(i,t,phase,energy,story,pose=None):
    f=original(i,t,phase,energy,story,pose)
    if i>=11:
        q=i-11+phase
        x=475+122*q+56*math.sin(q*5);y=1100-280*q+60*math.sin(q*8)
        cartoon.light(f,x,y,96)
        draw=ImageDraw.Draw(f)
        for sign in [-1,1]:
            cartoon.ball(draw,x+sign*10,y-7,6+4*math.sin(t*34),10,'#d2fff5')
        cartoon.ball(draw,x,y,7,11,'#302645');cartoon.ball(draw,x,y+6,7,7,'#fff98a')
    return f
cartoon.frame=shot
cartoon.produce(story,d)
assert wave.open(str(d/'audio.wav')).getnframes()==60*48000
sp.run('ffmpeg -v error -y -i minute/story.mp4 -i minute/story.srt -c:v copy -c:a copy -c:s mov_text -metadata:s:s:0 language=kaz -movflags +faststart minute/ERR-Star-60.mp4'.split(),check=True)
