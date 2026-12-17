import json,pathlib,re
icons={}
for name in 'house folder-open settings globe chevron-down plus arrow-up-right sparkles scroll-text image mic scissors arrow-left clapperboard film smartphone play trash-2 download copy x arrow-up arrow-down audio-lines chevron-right check video file-text upload pencil folder-clock wand-sparkles circle-help save loader-circle circle-check menu square-pen images monitor sliders-horizontal'.split():
 p=pathlib.Path('node_modules/lucide-static/icons/'+name+'.svg')
 icons[name]=re.search(r'<svg[^>]*>(.*)</svg>',p.read_text(),re.S)[1].strip()
open('public/icons.js','w').write('const icons='+json.dumps(icons))
