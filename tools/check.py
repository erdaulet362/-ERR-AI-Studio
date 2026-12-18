from search import *
import subprocess
for name,term in zip(json.loads((base/'refs.lock').read_text()),['animation','motion','character','color','brief','runbook'],strict=True):
 hits=search(name,term)
 print(name,len(hits))
 assert hits
sys.path.insert(0,str(base/'ui-ux-pro-max-skill/scripts'))
import core
assert core.search('animation','ux')['count']>0
subprocess.run(['node','-e',"""const {gsap}=require('gsap');let o={x:0},t=gsap.to(o,{x:100,ease:'none',paused:true});for(let i=0;i<=30;i++){t.progress(i/30);if(Math.abs(o.x-i*100/30)>.001)throw Error()}gsap.ticker.sleep()"""],cwd=base,check=True)
