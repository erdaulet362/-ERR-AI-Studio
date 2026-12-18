// All measurements stay on the owner's device. No network access.
function measureShorts(input){
 const counts=input.views.trim().split(/[\s,;]+/)
 if(counts.length!==20||!counts.every(n=>/^\d+$/.test(n)&&Number.isSafeInteger(Number(n))))throw Error('20')
 const views=counts.map(Number),sorted=views.slice().sort((a,b)=>a-b)
 const median=(sorted[9]+sorted[10])/2
 const hits=views.map((v,i)=>({i:i+1,x:median?v/median:null})).filter(row=>row.x>=3)
 const retention=input.retention.trim()
 let drop=null
 if(retention){
  const entries=retention.split(/\s+/).map(pair=>{
   if(!/^\d+(?:\.\d+)?:\d+(?:\.\d+)?$/.test(pair))throw Error('retention')
   return pair.split(':').map(Number)
  })
  if(entries.length<2||entries.some(([s,r],i)=>!Number.isFinite(s+r)||(i&&entries[i-1][0]>=s)))throw Error('retention')
  for(let i=1;i<entries.length;i++){
   const delta=entries[i-1][1]-entries[i][1]
   if(delta>0&&(!drop||delta>drop.delta))drop={start:entries[i-1][0],end:entries[i][0],delta}
  }
 }
 return {median,hits,drop}
}
function overlap(a,b){
 const grams=s=>{
  const words=s.toLowerCase().normalize('NFC').match(/[\p{L}\p{N}]+/gu)||[]
  return new Set(words.slice(2).map((_,i)=>words.slice(i,i+3).join(' ')))
 }
 const x=grams(a),y=grams(b)
 if(Math.min(x.size,y.size)<5)return null
 const common=[...x].filter(t=>y.has(t)).length
 return common/(x.size+y.size-common)
}
function insights(){
 return '<details class="panel"><summary>'+tr('Аналитика Shorts','Shorts талдауы','Shorts analytics')+'</summary><form id="insights"><p>'+tr('Введите просмотры 20 Shorts одного формата за одинаковый срок. Только ваши данные. Пороги 3×, 5×, 10× — ориентиры.','Бірдей мерзімдегі, бір форматтағы 20 Shorts қаралымын енгізіңіз. 3×, 5×, 10× — бағдар.','Enter views for 20 comparable Shorts at the same age. Thresholds 3×, 5×, 10× are heuristics.')+'</p><textarea name="views" required maxlength="450"></textarea><label>'+tr('Удержание одного ролика · секунда:процент через пробел, необязательно','Бір видеоның көрсеткіші · секунд:пайыз, арасына бос орын қойыңыз','Optional retention · second:percent separated by spaces')+'<textarea name="retention" maxlength="2500"></textarea></label><button class="chip">'+tr('Рассчитать','Есептеу','Calculate')+'</button><p id="metricResult"></p></form></details>'
}
if(typeof document!=='undefined')document.addEventListener('submit',e=>{
 if(e.target.id!=='insights')return
 e.preventDefault()
 const result=document.getElementById('metricResult')
 try{
  const {median,hits,drop}=measureShorts(Object.fromEntries(new FormData(e.target)))
  result.textContent=tr('Медиана','Медиана','Median')+' '+median+' · '+(median?(hits.map(({i,x})=>'#'+i+' ≥'+(x>=10?10:x>=5?5:3)+'×').join(', ')||'—'):tr('Нельзя делить на ноль','Нөлге бөлу мүмкін емес','Zero baseline'))+
   (drop?' · '+tr('Наибольшее падение','Ең үлкен төмендеу','Largest drop')+' '+drop.start+'–'+drop.end+' s · −'+drop.delta.toFixed(1)+' '+tr('п. п.','п. т.','pp'):'')
 }catch(err){result.textContent=err.message==='20'?tr('Нужно 20 целых значений','20 бүтін сан керек','Enter 20 counts'):tr('Проверьте порядок секунд и проценты','Секунд пен пайызды тексеріңіз','Check seconds and percentages')}
})
if(typeof module!=='undefined')module.exports={measureShorts,overlap}
