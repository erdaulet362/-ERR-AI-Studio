"""Köldegi jūldyz. An original illustrated, dialogue-driven 2D puppet stage."""
import sys
sys.path.insert(0,'vendor')
import math, random, subprocess, json
from pathlib import Path
from math import sin,cos,pi
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from functools import lru_cache
import numpy as np
from score import sound

W,H=1080,1920
font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def ball(d,x,y,w,h,c):
    d.ellipse((x-w,y-h,x+w,y+h),fill=c)
def star(d,x,y,r,c):
    d.polygon([(x+sin(a*pi/4)*r*(.34 if a%2 else .79),y-cos(a*pi/4)*r*(.34 if a%2 else 1)) for a in range(8)],c)
@lru_cache
def glow(r):
    im=Image.new('RGBA',(2*r,2*r))
    d=ImageDraw.Draw(im)
    for a in range(r,0,-1):ball(d,r,r,a,a,(255,197,75,int(172*(1-a/r)**2)))
    return im
def light(im,x,y,r):
    g=glow(r);im.paste(g,(int(x-r),int(y-r)),g)
@lru_cache
def background():
    rng=random.Random(22)
    pic=Image.new('RGB',(W,H))
    d=ImageDraw.Draw(pic)
    for a,b,c1,c2 in [(0,410,(17,16,62),(67,62,153)),(410,866,(67,62,153),(247,155,181)),(866,1500,(101,97,182),(20,42,95)),(1500,H,(20,42,95),(10,17,53))]:
        for y in range(a,b):d.line((0,y,W,y),tuple(round(u+(v-u)*(y-a)/(b-a)) for u,v in zip(c1,c2)))
    for _ in range(210):
        x=rng.randrange(W);y=rng.randrange(700)
        star(d,x,y,rng.choice([2,3,5,8]),rng.choice(['#ffedba','#a7abe5','#d5cbfc']))
    ball(d,190,260,79,79,'#ffe5b2');ball(d,219,229,74,76,'#302867')
    for layer,color in enumerate(['#785ea2','#53478a','#322f6c']):
        for x in range(-200,1400,184):
            y=rng.randint(475,630)+layer*98
            d.polygon([(x-266,884),(x,y),(x+255,884)],color)
            if layer==0:d.polygon([(x,y),(x-65,y+103),(x-6,y+56),(x+26,y+83),(x+56,y+73)],'#f3bad1')
    for _ in range(70):
        x=rng.randrange(W);y=rng.randrange(752,863)
        for j in range(3):d.polygon([(x,y-77+j*19),(x-18-j*5,y+j*9),(x+18+j*5,y+j*9)],'#202653')
    for _ in range(185):
        x=rng.randrange(W); y=rng.randrange(920,1810)
        d.rounded_rectangle((x,y,x+rng.randrange(12,100),y+3),2,fill=('#837fcb' if y<1250 else '#424577'))
    for side in [0,W]:
        for j in range(5):
            x=abs(side-j*43);y=250+100*j
            for k in range(8):d.polygon([(x,y+k*69),(x-72-k*12,y+k*69+155),(x+72+k*12,y+k*69+155)],'#181d49')
    for x in [25,990]:
        ball(d,x,1052,467,96,'#141838');ball(d,x,1032,467,86,'#317483')
        ball(d,x,1009,464,70,'#4aaca7')
    for j in range(48):
        x=rng.randint(0,168);x=x if j%2 else W-x;y=rng.randrange(1390,1920)
        d.line((x,1919,x+31,y),fill='#11203e',width=9)
        ball(d,x+30,y,14,40,'#985387')
    return pic

def actor(im,who,x,y,scale,bob,gaze,blink,openmouth,wave,pose,mood):
    d=ImageDraw.Draw(im)
    def pt(a,b):return (x+scale*a,y+scale*b)
    def o(a,b,w,h,color):ball(d,*pt(a,b),scale*w,scale*h,color)
    def poly(points,color):d.polygon([pt(*v) for v in points],color)
    fur,shade,accent=('#fff0d8','#dbc4ca','#ff695c') if not who else ('#ec7838','#b04430','#64d8c5')
    dark='#34253b'
    o(0,0,158,22,'#235366')
    if who:
        for a in range(10):
            o(100+a*11,-94-a*9+17*sin(bob+a/5),58,55,fur if (a//3)%2 else shade)
    o(0,-111,101,118,shade);o(0,-113,93,105,fur);o(0,-99,65,85,'#fff1ca')
    for s in [-1,1]:
        o(s*65,-24,54,29,fur)
        o(105*s,-131-75*(s==gaze)*wave,36,50,shade)
        o(105*s,-138-75*(s==gaze)*wave,33,44,fur)
    poly([(-80,-203),(-112,-59),(-69,-83),(-52,-165)],accent)
    o(0,-190,111,40,accent)
    y+=bob
    x+=gaze*wave*12
    for s in [-1,1]:
        if not who:
            o(s*76,-466,52,144,shade);o(s*76,-471,48,139,fur);o(s*76,-474,28,109,'#f4a598')
        else:
            o(s*115,-382,64,70,shade);o(s*115,-387,58,64,fur);o(s*115,-390,36,40,dark)
    o(0,-305,162,128,shade);o(0,-314,161,126,fur)
    if who:
        for s in [-1,1]:
            o(98*s,-285,56,60,'#ffe2b4')
            o(66*s,-306,55,56,shade)
            o(62*s,-366,31,15,'#ffdaaf')
    o(gaze*8,-260,74,50,'#fff3d9')
    for s in [-1,1]:
        a=s*62+gaze*14
        brow=-353-12*mood
        d.arc([*pt(a-23,brow-9),*pt(a+23,brow+12)],190,345,fill=dark,width=5)
        o(a,-307,27,35 if not blink else 4,dark)
        if not blink:
            o(a+gaze*4,-302,21,25,'#20192e')
            o(a-6,-319,9,10,'white');o(a+9,-304,4,4,'#fff5dc')
        o(s*107,-266,23,11,'#fb9a84')
    o(gaze*16,-274,15,10,dark)
    width=18
    if pose is not None:width,openmouth=pose
    if openmouth>0:
        o(gaze*16,-245,width,openmouth,dark)
        if openmouth>9:o(gaze*16,-241+openmouth*.45,10,openmouth*.37,'#f67f8b')
    elif mood>.45:o(gaze*16,-244,13,3,dark)
    else:d.arc([*pt(gaze*16-20,-266),*pt(gaze*16+20,-241)],4,176,fill=dark,width=5)

def frame(i,t,phase,energy,story,pose=None):
    im=background().copy();d=ImageDraw.Draw(im)
    for k in range(13):
        x=70+(k*117)%940+24*sin(t+k);y=442+150*cos(t*.7+k*5)
        light(im,x,y,28);ball(d,x,y,4,4,'#ffedbc')
    x=582+56*sin(t*.38);y=272+36*cos(t*.65)
    if i>=7:
        light(im,x,y,239);star(d,x,y,67+sin(t*4)*6,'#fff4ad');star(d,x,y,33,'white')
    rx=540+35*sin(t*1.8);ry=1265+19*cos(t*2)
    spread=0
    if i==4:spread=min(1,phase*2.2)
    if i==5:spread=1-phase
    light(im,rx,ry,237)
    for k in range(6):
        a=(t*200+k*48)%288
        d.ellipse((rx-a,ry-a*.29,rx+a,ry+a*.29),outline='#888ed3',width=3)
    for k in range(14):
        c=cos(k*25+t)*spread*315
        star(d,rx+c,ry+spread*114*sin(k*75+t),12 if spread>.15 else 3,'#ffe89c')
    if spread<.9:star(d,rx,ry,68*(1-spread)+5*sin(t*3),'#ffea7c');star(d,rx,ry,35*(1-spread),'#fffbe6')
    who,line=story['lines'][i]
    for a in [0,1]:
        talking=who==a
        amp=max(0,min(1,(energy-.024)*11)) if talking else 0
        pos=270 if not a else 798
        bob=6*sin(t*3+a)-amp*11
        lift=math.sin(pi*phase)**2 if talking else 0
        mood=(1 if i in (0,1,3,4,6,8) else .15)*sin(pi*phase)
        bounce=(10+16*mood)*sin(phase*pi)**2
        actor(im,a,pos,1030-bounce,1.04+lift*.075,bob,1 if not a else -1,
              (t+.45*a+.7)%3.1<.115,int(amp*21) if amp>.12 else 0,lift,pose if talking else None,mood)
    if i in (2,3,4):
        h=phase if i==2 else 1-phase if i==4 else 1
        end=(380+168*h,900+360*h)
        d.line((380,889,*end),fill='#9e583c',width=16)
        d.line((385,886,*end),fill='#efb572',width=5)
        ball(d,end[0],end[1],12,12,'#ffd29b')
    # Ease back to the master shot at each edit. Captions remain fixed.
    z=sin(pi*phase)**2*(.10 if i in (0,3,6,8,10) else .045)
    cx=330 if not who else 750
    im=im.resize((W,H),Image.Resampling.BILINEAR,box=(cx*z,760*z,W-(W-cx)*z,H-(H-760)*z))
    d=ImageDraw.Draw(im)
    if i==0:
        d.text((540,112),story['title'],anchor='mm',fill='#fff4ce',font=face(61))
    d.rounded_rectangle((76,1395,940,1667),radius=56,fill='#11152e')
    d.text((508,1443),story['names'][who],anchor='mm',font=face(37),fill=['#ffad99','#84efe3'][who])
    d.rounded_rectangle((128,1637,128+int(755*phase)+1,1643),radius=3,fill=['#ffad99','#84efe3'][who])
    lines=['']
    for word in line.split():
        if d.textlength(lines[-1]+' '+word,font=face(45))>820:lines.append('')
        lines[-1]=(lines[-1]+' '+word).strip()
    size=45 if len(lines)<=3 else 37
    d.multiline_text((508,1555),'\n'.join(lines),font=face(size),fill='white',anchor='mm',align='center',spacing=10)
    return im
@lru_cache
def face(size):return ImageFont.truetype(font,size)
def produce(story,folder,step=lambda *args:None):
    starts,audio,poses=sound(story,folder,step)
    args=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','pipe:0','-i',str(folder/'audio.wav'),'-c:v','libx264','-preset','veryfast','-threads','2','-crf','19','-profile:v','baseline','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(folder/'render.mp4')]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        try:
            for i,(a,b) in enumerate(zip(starts,starts[1:])):
                for k in range(a,b):
                    if k%12==0 or k==a: step('frames',k,starts[-1])
                    energy=np.sqrt(np.mean(audio[k*2000:(k+1)*2000]**2))
                    im=frame(i,k/24,(k-a)/(b-a),energy,story,poses[i][k-a] if poses[i] else None)
                    if k==0:im.save(folder/'cover.jpg',quality=95)
                    proc.stdin.write(im.tobytes())
            proc.stdin.close()
            if proc.wait(timeout=45):raise RuntimeError('render')
        finally:
            if proc.poll() is None:proc.kill()
    step('check',0)
    out=folder/'render.mp4'
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',out]))
    v,a=info['streams']
    if (v['width'],v['height'],v['r_frame_rate'],a['codec_name'])!=(W,H,'24/1','aac') or abs(float(v['duration'])-float(a['duration']))>.05:raise ValueError('AV')
    out.replace(folder/'story.mp4')
if __name__=='__main__':
    produce(json.load(open('story.json')),Path('data/first'))
