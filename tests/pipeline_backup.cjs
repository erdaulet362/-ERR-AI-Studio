const vm=require('vm'),fs=require('fs'),assert=require('node:assert/strict'),{File}=require('node:buffer')
const p={id:1,kind:2,ratio:'9:16',lang:'kk',script:'sample',pipeline:{id:'test',key:'identity',stage:'ready',voice:'Kore',nextImageAt:0,error:''},scenes:[{file:new File(['png'],'a.png',{type:'image/png'}),pipeVoice:new File(['wav'],'a.wav',{type:'audio/wav'}),sec:2,autoIndex:0,pipeKey:'test'}],autoPlan:[{visual:'example',narration:'Сәлем!',sec:2}],audio:new File(['mix'],'mix.wav',{type:'audio/wav'}),pipelineOutput:new File(['mp4'],'a.mp4',{type:'video/mp4'})}
let backup,restored
const ctx=vm.createContext({p,Blob,File,TextEncoder,Date,t:(r)=>r,modal:()=>{},dl:b=>{backup=b;return ''},store:async(a,v)=>{assert.equal(a,'put');restored=v},change:()=>{},toast:()=>{},saved:()=>''})
vm.runInContext(fs.readFileSync('public/production.js','utf8'),ctx)
;(async()=>{
 vm.runInContext('backup()',ctx)
 await vm.runInContext('restore',ctx)(backup)
 assert.equal(restored.pipeline.id,'test')
 assert.equal(restored.scenes[0].pipeKey,'test')
 assert.equal(await restored.scenes[0].file.text(),'png')
 assert.equal(await restored.scenes[0].pipeVoice.text(),'wav')
 assert.equal(await restored.audio.text(),'mix')
 assert.equal(await restored.pipelineOutput.text(),'mp4')
 console.log('V13 .err checkpoint round trip OK')
})().catch(e=>{console.error(e);process.exitCode=1})
