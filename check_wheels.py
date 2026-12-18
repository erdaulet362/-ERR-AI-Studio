import zipfile,pathlib,json,urllib.request,hashlib,subprocess,sys,concurrent.futures
from packaging.tags import sys_tags
from packaging.utils import parse_wheel_filename
P=pathlib.Path
tags=set(sys_tags())
def get(name):
 d=json.loads(P('checks/'+name+'.json').read_text());assert not d['vulnerabilities']
 a=next(x for x in d['urls'] if x['filename'].endswith('.whl') and parse_wheel_filename(x['filename'])[3]&tags and 'manylinux' in x['filename'] and not x['yanked'])
 f=P('wheels')/a['filename'];assert a['url'].startswith('https://files.pythonhosted.org/')
 if not f.exists():subprocess.run(['curl','-fsS','--max-time','65',a['url'],'-o',str(f)],check=True)
 assert hashlib.sha256(f.read_bytes()).hexdigest()==a['digests']['sha256']
 with zipfile.ZipFile(f) as z:
  assert all(not i.startswith('/') and '..' not in i.split('/') and not i.endswith('.pth') for i in z.namelist())
  print(name,f.name,sorted(set(i.split('/')[0] for i in z.namelist()))[:6],a['digests']['sha256'])
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(get,['piper-tts','pillow-heif','numpy']))
