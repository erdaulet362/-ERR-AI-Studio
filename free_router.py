"""FreeLLMAPI client. Catalog availability is not proof of pricing."""
import json, os, re, threading, time
from urllib.parse import urlsplit
import httpx
from fastapi import HTTPException

def ids(raw):
    if raw.strip().startswith('['):
        try:
            values = json.loads(raw)
        except ValueError:
            return []
    else:
        values = re.split(r'[,;\s]+', raw)
    return list(dict.fromkeys(x.strip() for x in values if isinstance(x,str) and
        re.fullmatch(r'[\w./:-]{1,150}',x.strip()) and
        x.strip().lower().split(':')[0] not in ('auto','fusion')))

def normalize(raw):
    try:
        url = raw.strip().rstrip('/')
        u = urlsplit(url)
        if (not u.hostname or u.username or u.password or u.query or u.fragment
            or (u.path not in ('','/v1') and (u.hostname,u.path) not in {('generativelanguage.googleapis.com','/v1beta/openai'),('api.groq.com','/openai/v1'),('openrouter.ai','/api/v1')})
            or not (u.scheme=='https' or
            u.scheme=='http' and u.hostname in ('127.0.0.1','localhost','::1'))):
            return ''
        return url if u.path else url+'/v1'
    except ValueError:
        return ''

class Router:
    def __init__(self, env=None, client=None):
        cfg=os.environ if env is None else env
        self.url=normalize(cfg.get('FREELLMAPI_URL',''))
        self.key=re.sub('^Bearer +','',cfg.get('FREELLMAPI_KEY','').strip(),flags=re.I)
        self.allowed=ids(cfg.get('FREE_MODELS',''))
        self.discover_free='FREE_MODELS' not in cfg and self.url=='https://err-freellmapi.onrender.com/v1'
        self.fallback=ids(cfg.get('FREE_CHAT_FALLBACKS',''))
        self.media=[ids(cfg.get(k,'')) for k in ('FREE_IMAGE_MODELS','FREE_SPEECH_MODELS')]
        self.models=[m for m in self.allowed if not any(m in group for group in self.media)]
        self.enabled=bool(self.url and self.key and self.allowed)
        self.client=client or httpx
        self.until=0
        self.lock=threading.Lock()

    @property
    def provider(self):
        host=urlsplit(self.url).hostname
        return {'generativelanguage.googleapis.com':'gemini','api.groq.com':'groq',
                'openrouter.ai':'openrouter'}.get(host,'openai-compatible')

    def call(self,path,data=None):
        try:
            fn=self.client.get if data is None else self.client.post
            res=fn(self.url+'/'+path,follow_redirects=False,
               headers={'Authorization':'Bearer '+self.key},**({} if data is None else {'json':data}),timeout=httpx.Timeout(35 if data is None else 125,connect=12))
        except httpx.TimeoutException:
            raise HTTPException(504,'timeout') from None
        except (httpx.HTTPError,ValueError,UnicodeError):
            raise HTTPException(502,'network') from None
        if res.status_code!=200:
            reason={401:'invalid_key',403:'denied',404:'route',429:'quota',402:'billing_blocked'}.get(res.status_code,'temporary' if res.status_code in (502,503) else 'provider')
            raise HTTPException(429 if reason=='quota' else 502,reason)
        return res

    def status(self, refresh=False):
        with self.lock:
            if self.until>time.monotonic() and not refresh:
                return self.snapshot
            error=''; available=[]; online=False; free=[]
            if not self.url: error='url'
            elif not self.key: error='key'
            else:
                try:
                    rows=self.call('models' if self.provider in ('gemini','groq','openrouter') else 'models?available=true').json()['data']
                    if not isinstance(rows,list): raise ValueError()
                    for row in rows:
                        if not isinstance(row,dict) or not isinstance(row.get('id'),str):continue
                        if row.get('available',True) not in (True,'true','1') or row.get('enabled',True) not in (True,'true','1') or row.get('unavailable_reason'):continue
                        if row.get('paid') or row.get('free') is False:continue
                        pricing=row.get('pricing') or {}
                        if not isinstance(pricing,dict) or any(str(x) not in ('0','0.0','0.00') for x in pricing.values()):continue
                        model_id=row['id']
                        if self.provider == 'gemini' and model_id.startswith('models/'):
                            model_id=model_id[len('models/'):]
                        valid=ids(json.dumps([model_id]))
                        available.extend(valid)
                        if (self.discover_free and row.get('owned_by')=='openrouter'
                            and row['id'].endswith(':free') and row.get('available') is True):
                            free.extend(valid)
                    online=True
                except HTTPException as e: error=e.detail
                except (ValueError,KeyError,TypeError):error='catalog'
            def allowed(group):return [m for m in group if m in self.allowed and m in available]
            # This FreeLLMAPI revision exposes only chat in /models.
            # Explicit, operator-approved media IDs require a separate live test.
            image,speech=([m for m in group if online and m in self.allowed] for group in self.media)
            chat=[m for m in allowed(self.allowed) if not any(m in group for group in self.media)]
            if self.discover_free:chat=list(dict.fromkeys(free))
            if online and not (self.allowed or chat):error='allowlist'
            elif online and not (available or image or speech):error='no_provider'
            elif online and not (chat or image or speech):error='no_match'
            self.snapshot=dict(remote=online,reason=error,provider=self.provider,models=[chat,image,speech],
                 fallbacks=chat[:3] if self.discover_free else [m for m in self.fallback if m in chat],
                 catalog=list(dict.fromkeys(available))[:200], discovered=len(available), configured=len(chat) if self.discover_free else len(self.allowed))
            self.until=time.monotonic()+(45 if online else 10)
            return self.snapshot

    def request(self,path,**data):
        status=self.status()
        slot={'chat/completions':0,'images/generations':1,'audio/speech':2}[path]
        if not status['remote']:raise HTTPException(503,status['reason'])
        if data['model'] not in status['models'][slot]:raise HTTPException(403,'model_blocked')
        chain=[data['model']]
        if slot==0:chain.extend(x for x in status['fallbacks'] if x not in chain)
        for idx,model in enumerate(chain[:3]):
            try:
                res=self.call(path,{**data,'model':model})
                res.extensions['selected_model']=model
                return res
            except HTTPException as e:
                if e.detail=='invalid_key':self.until=0
                if e.detail not in ('quota','temporary') or idx>=min(2,len(chain)-1):raise
router=Router()
