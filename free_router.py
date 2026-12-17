"""Server-only routing for explicitly approved model IDs."""
import os
from urllib.parse import urlsplit
import httpx
from fastapi import HTTPException

class Router:
 def __init__(self):
  self.url=os.getenv('FREELLMAPI_URL','').rstrip('/')
  self.key=os.getenv('FREELLMAPI_KEY','')
  self.models=list(dict.fromkeys(x.strip() for x in os.getenv('FREE_MODELS','').split(',') if x.strip() and x.strip().lower()!='auto'))
  self.chat=[x.strip() for x in os.getenv('FREE_CHAT_FALLBACKS','').split(',') if x.strip() in self.models]
  try:
   u=urlsplit(self.url)
   self.enabled=bool(self.key and self.models and u.path.endswith('/v1') and not (u.username or u.password or u.query or u.fragment) and (u.scheme=='https' and u.hostname or u.scheme=='http' and u.hostname in ('127.0.0.1','localhost')))
  except ValueError:self.enabled=False
 def status(self):
  return {'configured':self.enabled,'models':self.models if self.enabled else [],'chat_fallbacks':self.chat if self.enabled else [],'live_verified':False}
 def request(self,path,**data):
  model=data.get('model')
  if not self.enabled or model not in self.models:raise HTTPException(503,'Router not configured or model not approved')
  candidates=list(dict.fromkeys([model]+(self.chat if path=='chat/completions' else [])))
  for candidate in candidates:
   try:
    r=httpx.post(self.url+'/'+path,headers={'Authorization':'Bearer '+self.key},json={**data,'model':candidate},timeout=35,follow_redirects=False)
   except (httpx.ConnectError,httpx.ConnectTimeout):continue
   except httpx.RequestError:raise HTTPException(502,'Provider request failed; not retried to avoid duplicate work') from None
   if r.status_code==200:return r
   if r.status_code in (429,503):continue
   raise HTTPException(502,'Provider rejected request')
  raise HTTPException(503,'Approved providers unavailable or rate limited')
