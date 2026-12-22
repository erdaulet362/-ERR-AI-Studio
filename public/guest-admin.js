let guestAdminState=null
function guestAdminPanel(){
 const label=guestAdminState===null?tr('Статус не проверен','Күйі тексерілмеген','Status unchecked'):guestAdminState.enabled?tr('Включён','Қосылған','Enabled'):tr('Выключен','Өшірілген','Disabled')
 return '<div class="panel"><h3>'+tr('Гостевой режим','Қонақ режимі','Guest mode')+'</h3><p>'+label+' · '+tr('2 видео на сервер в сутки, без аккаунта.','Серверге тәулігіне 2 видео, аккаунтсыз.','2 videos per server per day, no account.')+'</p><p><a href="/guest" target="_blank" rel="noreferrer">'+tr('Открыть гостевую страницу','Қонақ бетін ашу','Open guest page')+'</a></p><div class="row">'+btn('guestAdminStatus',tr('Обновить статус','Күйін жаңарту','Refresh status'),'chip')+btn('guestAdminOn',tr('Включить','Қосу','Enable'),'primary')+btn('guestAdminOff',tr('Выключить','Өшіру','Disable'),'chip')+'</div><p>'+tr('Free Tier и отключённый биллинг обязательны. После перезапуска бесплатного сервера включите снова.','Free Tier және өшірулі биллинг қажет. Тегін сервер қайта іске қосылса, қайта қосыңыз.','Free Tier with billing disabled is required. Enable again after a free server restart.')+'</p></div>'
}
async function guestAdminAction(action){
 if(busy)return
 if(action==='guestAdminOn'&&!v11Confirm())return
 busy=true
 try{
  let r=await fetch('/api/guest/config',action==='guestAdminStatus'?{}:{method:'POST',headers:{'x-studio':'1','Content-Type':'application/json'},body:JSON.stringify({enable:action==='guestAdminOn',confirm_free_tier:action==='guestAdminOn'})})
  if(!r.ok)throw Error('HTTP '+r.status)
  guestAdminState=await r.json()
  draw()
 }catch(e){toast(e.message)}finally{busy=false}
}
