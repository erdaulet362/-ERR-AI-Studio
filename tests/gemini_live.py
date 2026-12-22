"""Optional live Gemini check. Never prints or stores the API key."""
import os,sys,getpass
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from free_router import Router

key=(os.getenv('GEMINI_API_KEY') or getpass.getpass('Gemini API key (hidden): ')).strip()
if not key:raise SystemExit('Set GEMINI_API_KEY only in your terminal or Render secret settings.')
model=os.getenv('GEMINI_MODEL','gemini-3.5-flash-lite')
router=Router({'FREELLMAPI_URL':'https://generativelanguage.googleapis.com/v1beta/openai',
               'FREELLMAPI_KEY':key,'FREE_MODELS':model})
status=router.status(refresh=True)
if model not in status['models'][0]:raise SystemExit('Gemini model unavailable: '+status['reason'])
reply=router.request('chat/completions',model=model,messages=[
    {'role':'system','content':'Reply with exactly ERR_OK'},
    {'role':'user','content':'Connection test'}]).json()
if reply['choices'][0]['message']['content'].strip()!='ERR_OK':raise SystemExit('Unexpected Gemini response')
print('Gemini live check: OK ·',model)
