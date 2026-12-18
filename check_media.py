from playwright.sync_api import sync_playwright
import wave,json,base64,subprocess,hashlib,pathlib
d=pathlib.Path('runtime/minute')
video=d/'ERR-Star-60.mp4'
with wave.open(str(d/'audio.wav')) as f:
 f.setpos(f.getframerate());data=base64.b64encode(f.readframes(48000)).decode()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium')
 page=b.new_page(offline=True,viewport={'width':390,'height':844})
 page.set_content('<html lang=kk><style>body{background:#2b1e3e;color:#e6e6fa;text-align:center;font:18px sans-serif}img{width:330px;border-radius:12px}small{color:#a490c2}</style><h2>Көлдегі жұлдыз</h2><img src="data:image/jpeg;base64,'+base64.b64encode((d/'cover-small.jpg').read_bytes()).decode()+'"><p>Айша мен Томпи</p><small>01:00 • Қазақша</small></html>')
 result=page.evaluate("""async(data)=>{const a=Int16Array.from?new Int16Array(Uint8Array.from(atob(data),c=>c.charCodeAt(0)).buffer):[];let c=new OfflineAudioContext(1,48000,48000),b=c.createBuffer(1,48000,48000);b.copyToChannel(Float32Array.from(a,v=>v/32768),0);let s=c.createBufferSource();s.buffer=b;s.connect(c.destination);s.start();let v=(await c.startRendering()).getChannelData(0);return [Math.sqrt(v.reduce((s,x)=>s+x*x,0)/v.length),document.body.scrollWidth<=390,document.images[0].naturalWidth]}""",data)
 assert result[0]>.003 and result[1:] ==[True,540]
 page.screenshot(path=str(d/'mobile.png'));print('Playwright + Web Audio',b.version,result);b.close()
