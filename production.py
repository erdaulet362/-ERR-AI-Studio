"""Execute the local minute through the original app's project, planner and record store."""
from pathlib import Path
import json,hashlib,subprocess as sp,tomllib,os,re,sys,time,uuid
from contextlib import closing
if __name__ == "__main__" and sys.argv[1:2] == ["--provider-check"]:
    from provider_check import main
    raise SystemExit(main())

if __name__ == "__main__" and sys.argv[1:2] == ["--one-drop"]:
    del sys.argv[1]
    import runpy
    runpy.run_module("one_drop", run_name="__main__")
    raise SystemExit(0)

if __name__ == "__main__" and sys.argv[1:2] == ["--night-window"]:
    del sys.argv[1]
    if sys.argv[1:2] == ["--scene-review"]:
        del sys.argv[1]
        from scene_orchestrator import main
        main()
        raise SystemExit(0)
    import runpy
    runpy.run_module("night_release", run_name="__main__")
    raise SystemExit(0)

if __name__ == "__main__" and sys.argv[1:2] == ["--tor"]:
    del sys.argv[1]
    from tor_release import main
    main()
    raise SystemExit(0)

import foundation,planning,studio_ops,clipper
from PIL import Image,ImageDraw,ImageFont
import numpy as np
d=Path('minute');proj=Path('..').resolve();root=proj.parent
video=d/'ERR-Star-60.mp4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def shell(*args):return sp.check_output(args)
story=json.load(open(d/'story.json'))
source=json.load(open('../source/story.json'))
config=sorted((root/'.codex/agents').glob('*.toml'))
agents={tomllib.loads(p.read_text())['name']:p for p in config}
assert len(agents)==22
if not (d/'project.id').exists():
 p=foundation.create(foundation.Project(title=story['title'],language='kk',characters=[{'name':n} for n in story['names']],idea='A reflection on the lake',scenes=[{'lines':story['lines']}]))['id']
 (d/'project.id').write_text(p)
else:p=(d/'project.id').read_text().strip()
if not foundation.tasks(p):planning.pipeline(p,planning.Plan(mode='manual'))
steps={}
def stage(name,kind,needs,**data):
 a=agents[name]
 skill='jms-'+name.replace('_','-')
 path=root/'.agents/skills'/skill/'SKILL.md'
 assert name not in steps and '$'+skill in a.read_text() and 'name: '+skill in path.read_text()
 dep={k:steps[k]['sha'] for k in needs.split()}
 out=dict(owner=name,skill=skill,revision=sha(a),inputs=dep,output=data)
 out['sha']=hashlib.sha256(json.dumps(out,sort_keys=True).encode()).hexdigest()
 rid=uuid.uuid5(uuid.NAMESPACE_URL,p+name).hex
 with closing(studio_ops.connect()) as conn,conn:
  studio_ops.project(conn,p)
  conn.execute('INSERT OR REPLACE INTO records VALUES(?,?,?,?,?)',(rid,p,kind,json.dumps(out,ensure_ascii=False),time.time()))
  for n,h in dep.items():
   r=conn.execute('select payload from records where project=? and id=?',(p,uuid.uuid5(uuid.NAMESPACE_URL,p+n).hex)).fetchone()
   assert json.loads(r[0])['sha']==h
 steps[name]=out
 return data
def skill(s):
 f=proj/'.agents/skills'/s/'SKILL.md';assert ('name: '+s) in f.read_text();return sha(f)
def go():
 research={}
 if '--build' in sys.argv:
  sys.path.insert(0,str(proj/'tools'))
  from trends import preflight
  snapshot=preflight('lake')
  research={name: {'status': item['status'], 'count': len(item['records'])}
            for name,item in snapshot['sources'].items()}
 brief=stage('trend_hunter','research','',basis='public-source preflight' if research else 'local story only',
             public_sources=research,theme=source['title'],source=sha(Path('../source/story.json')))
 stage('audience_analyst','analytics','trend_hunter',language='kk',format='9:16',views=None)
 stage('competitor_analyst','research','trend_hunter',external_examples=0,comparison='internal first-scene test',duration=float(shell('ffprobe','-v','error','-of','csv=p=0','-show_entries','format=duration','probe/story.mp4')))
 stage('market_researcher','providers','trend_hunter',voice='Piper ISSAI',licensed_dataset='CC BY 4.0',weights=sha(Path('models/kk_KZ-issai-high.onnx')))
 stage('showrunner','calendar','market_researcher competitor_analyst audience_analyst',title=brief['theme'],target_seconds=60,budget=0)
 stage('story_psychologist','world','showrunner',arc=['rescue','ripples','discovery','firefly'],roles=story['names'])
 sc=stage('story_writer','scenes','story_psychologist',lines=story['lines'],ending=story['lines'][len(source['lines']):])
 assert sc['lines'][:11]==source['lines']
 stage('economy_auditor','budgets','showrunner story_writer',local_only=True,api_cost=0,remote_generation=False)
 assert all(i in (0,1) for i,l in sc['lines']) and story['voices']==source['voices']
 stage('continuity_editor','characters','story_writer economy_auditor',cast=dict(zip(story['names'],story['voices'])))
 stage('retention_director','motion','continuity_editor',pause_frames=story['holds'],fps=24)
 if '--build' in sys.argv:
  sp.run([sys.executable,'../minute.py'],check=True)
  sp.run(['bash','../master.sh'],check=True)
 srt=(d/'story.srt').read_text()
 def sec(v):
  h,m,s=v.replace(',','.').split(':');return int(h)*3600+int(m)*60+float(s)
 segments=[]
 for block in srt.strip().split('\n\n'):
  _,tim,txt=block.split('\n',2);a,b=map(sec,tim.split(' --> '));segments.append(dict(start=a,end=b,text=txt))
 assert [s['text'] for s in segments]==[l for _,l in sc['lines']]
 stage('cinematography_director','scenes','retention_director',timeline=segments)
 stage('art_director','assets','cinematography_director',art=sha(Path('../source/cartoon.py')),theme=skill('theme-factory'))
 assert all(sha(Path(f))==h for h,f in [l.split() for l in Path('../source/models.sha256').read_text().splitlines() if 'issai' in l])
 stage('copyright_inspector','reviews','art_director market_researcher',attribution='IS2AI Kazakh_TTS, CC BY 4.0',release=False)
 info=json.loads(shell('ffprobe','-v','error','-show_streams','-of','json',str(video)))['streams']
 v,a,s=info
 assert (v['width'],v['height'],v['nb_frames'])==(1080,1920,'1440')
 stage('animation_director','motion','copyright_inspector cinematography_director',frames=int(v['nb_frames']),engine='Pillow',lip='energy')
 takes=sorted(d.glob('????????????????????????????????????????????????????????????????.wav'))
 assert len(takes)>=len(sc['lines'])
 stage('voice_director','voices','continuity_editor',takes=[sha(x) for x in takes],backend='Piper')
 stage('music_composer','assets','retention_director',score=sha(Path('../patch/score.py')),rate=48000)
 stage('sound_designer','assets','music_composer voice_director',wav=sha(d/'audio.wav'),measurement=(d/'sound.txt').read_text())
 assert shell('ffmpeg','-v','error','-i',str(video),'-map','0:s','-f','srt','-').decode().split()==srt.split()
 stage('editor_renderer','editor','sound_designer animation_director',sha256=sha(video),captions=len(segments))
 assert all(abs(float(x['duration'])-60)<.04 for x in [v,a]) and s['codec_name']=='mov_text'
 frames=np.frombuffer(shell('ffmpeg','-v','error','-i',str(video),'-vf','fps=2,scale=54:96,format=gray','-an','-f','rawvideo','-'),dtype='uint8').reshape(-1,54,96)
 changed=int((np.abs(np.diff(frames.astype(float),axis=0)).mean((1,2))>.08).sum())
 assert changed>110 and len(frames)==120
 stage('quality_reviewer','quality','editor_renderer',changed_samples=changed,frames_checked=len(frames),duration=60,verification=skill('verification-before-completion'))
 stage('final_critic','reviews','quality_reviewer',limits='Manual sampling only. Synthetic voices and amplitude-based lips. No publish.',review=skill('ponytail-review'))
 im=Image.open(d/'cover.jpg');im.thumbnail((540,960));im.save(d/'cover-small.jpg',quality=92)
 stage('thumbnail_designer','assets','final_critic',thumbnail=sha(d/'cover-small.jpg'))
 pack=stage('youtube_packager','channels','thumbnail_designer final_critic',title=story['title'],description='Айша мен Томпи көлге түскен жұлдызды қалай құтқармақ болды?',clips=clipper.suggest(segments,25,2),publish=False,skills=[skill(x) for x in ['copy-editing','humanizer','article-writing','writing-for-agents']])
 assert set(steps)==set(agents)
 with closing(studio_ops.connect()) as c,c:
  c.execute("update tasks set state='done' where project=? and stage in ('script','characters','voice','animation','render','quality') and state='planned'",(p,))
 assert len(studio_ops.records(p))>=22
 (d/'handoff.json').write_text(json.dumps(steps,indent=1,ensure_ascii=False))
 (d/'metadata.json').write_text(json.dumps(pack,indent=2,ensure_ascii=False))
 print('OK',len(steps),changed,sha(video))
if __name__=='__main__':go()
