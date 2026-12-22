import os, sys, getpass, subprocess
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
key = os.environ.get('GEMINI_API_KEY') or getpass.getpass('Google Gemini API key (hidden): ')
if not key.strip(): raise SystemExit('API key required')
model = input('Gemini model [gemini-3.5-flash-lite]: ').strip() or 'gemini-3.5-flash-lite'
os.environ.update(FREELLMAPI_URL='https://generativelanguage.googleapis.com/v1beta/openai', FREELLMAPI_KEY=key.strip(), FREE_MODELS=model, FREE_CHAT_FALLBACKS='', FREE_IMAGE_MODELS='', FREE_SPEECH_MODELS='', STUDIO_HOST='127.0.0.1')
raise SystemExit(subprocess.call([sys.executable,'server.py']))
