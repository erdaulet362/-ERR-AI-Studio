const vm=require('vm'),fs=require('fs'),assert=require('node:assert/strict'),{File}=require('node:buffer'),crypto=require('node:crypto')
const script='SCENE 1\nDURATION: 2\nVISUAL: blue box\nNARRATION: Сәлем!\nSCENE 2\nDURATION: 2\nVISUAL: yellow box\nNARRATION: Қош келдіңіз!'
const p={scenes:[],idea:'Example',ratio:'9:16',lang:'kk'}
let requests=[],checks=0,failure=true,storageFailure=false,now=100000
const cap={remote:true,models:[['gemini-3.5-flash-lite']],free_media:{tts:true,image:'Sana Classic'},video:true}
let ctx
const response=(blob,json)=>({ok:true,blob:async()=>blob,json:async()=>json})
const env={p,cap,db:{},busy:false,result:null,tab:0,File,Blob,FormData,crypto,Date:{now:()=>now},setTimeout:fn=>{now+=46000;fn()},confirm:()=>true,model:()=>cap.models[0][0],toast:()=>{},missing:()=>'',draw:()=>{},modal:()=>{},dialog:{close(){}},$:()=>({textContent:''}),store:async()=>{checks++;if(storageFailure)throw Error('disk full')},en:false,kk:true,esc:s=>s,btn:()=>'',link:()=>'',dl:()=>'',fetch:async(path,opt)=>{
 requests.push(path)
 if(path.startsWith('/api/status'))return response(null,cap)
 if(path==='/api/script')return response(null,{text:script})
 if(path==='/api/free-image')return response(new Blob(['png-test'],{type:'image/png'}))
 if(path==='/api/free-speech'){
  if(failure&&requests.filter(x=>x===path).length===2)return {ok:false,status:429,json:async()=>({detail:'quota'})}
  const wav=vm.runInContext('v11Wav([new Uint8Array(48000)],[1])',ctx)
  return response(wav)
 }
 if(path==='/render'){
  assert.equal(opt.body.getAll('scene').length,2)
  assert.ok(opt.body.get('audio').size>=192000)
  const cfg=JSON.parse(opt.body.get('config'))
  assert.equal(cfg.resolution,'720p')
  assert.equal(cfg.scenes[0].cues[0].end,1)
  assert.ok(!('pipeVoice' in cfg.scenes[0]))
  return response(new Blob([new Uint8Array([0,0,0,24,102,116,121,112]),new Uint8Array(24)],{type:'video/mp4'}))
 }
 throw Error(path)
}}
ctx=vm.createContext(env)
vm.runInContext(fs.readFileSync('public/v11.js','utf8')+'\n'+fs.readFileSync('public/pipeline.js','utf8'),ctx)
;(async()=>{
 await vm.runInContext('pipeAction()',ctx)
 assert.equal(p.pipeline.error,'quota');assert.equal(p.scenes.length,2);assert.ok(p.scenes[0].pipeVoice);assert.ok(!p.scenes[1].pipeVoice);assert.ok(!p.pipelineOutput)
 failure=false
 await vm.runInContext('pipeAction()',ctx)
 assert.equal(p.pipeline.stage,'ready');assert.ok(p.pipelineOutput);assert.equal(requests.filter(x=>x==='/api/script').length,1);assert.equal(requests.filter(x=>x==='/api/free-image').length,2);assert.equal(requests.filter(x=>x==='/api/free-speech').length,3);assert.equal(requests.filter(x=>x==='/render').length,1)
 const count=requests.length;await vm.runInContext('pipeAction()',ctx);assert.equal(requests.length,count)
 // Manual modification must fail closed, even when cached assets exist.
 delete p.pipelineOutput;p.script='changed'
 await vm.runInContext('pipeAction()',ctx)
 assert.match(p.pipeline.error,/Project changed/)
 assert.equal(requests.length,count+1)
 // Failed persistence before a new image prevents any inference.
 p.scenes=[];delete p.audio;delete p.pipeline;delete p.autoPlan;p.script=script
 storageFailure=true
 const before=requests.length;await vm.runInContext('pipeAction()',ctx)
 assert.equal(requests.length,before+1)
 assert.ok(checks>5)
 console.log('V13 pipeline: full run, quota recovery, no duplicates, changed input, storage failure OK')
})().catch(e=>{console.error(e);process.exitCode=1})
