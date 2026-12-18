from pathlib import Path
import json,hashlib,re,shutil,importlib.metadata as meta,collections,zipfile
root=Path('..')
rows=[r.split('|')[1:4] for r in (root/'ERR-STUDIOS/INTEGRATION_STATUS.md').read_text().splitlines() if r.startswith('|')][2:]
assert len(rows)==len({r[0] for r in rows})==64
plugins={'ECC':'article-writing','Anthropic Skills':'theme-factory','Humanizer':'humanizer','Marketing Skills':'copy-editing','Superpowers':'verification-before-completion','Matt Pocock Skills':'writing-for-agents','Ponytail':'ponytail-review'}
verified={'FFmpeg':'7.1.5, полное декодирование 1440 кадров, H.264/AAC/mov_text','Piper':'1.9.2, ISSAI high, озвучены 14 реплик','Playwright':'1.62.0, мобильная вёрстка с обложкой, Chromium 156','Web Audio':'OfflineAudioContext, контроль PCM исходной фонограммы','Seed Skill':'локальная адаптация seed-studio, тест финансовой модели и рынка на синтетических данных, вне ролика'}
names={re.sub('[^a-z0-9]','',d.name.lower()):d.version for d in meta.distributions() if d.name}
probes={};evidence=json.loads(Path('runtime/minute/handoff.json').read_text())
import subprocess,sys
subprocess.run([sys.executable,'-B','tools/check.py'],check=True)
refs=json.loads(Path('tools/refs.lock').read_text())
verified['GSAP']='3.13.0 • локальная интерполяция 31 точки, без встраивания в редактор'
sys.path.insert(0,'tools')
from verify_local import verify
from roles import routes,brief
verified.update(verify())
from edit_checks import check
assert check()==1625
verified["Napkin"]="Локальная адаптация 6.0.0 • tools/runbook.py, сохранение, объединение дублей и сортировка 10 записей проверены." 
assert len(routes)==16
for owner in {r[0] for r in routes.values()}:
 assert Path('../.codex/agents',owner+'.toml').is_file() and list(brief(owner))
for row in rows:
 n,old,note=row
 slug=n.lower().replace(' ','-')
 probes[n]=dict(binary=shutil.which(slug),python=names.get(re.sub('[^a-z0-9]','',slug)),skill=(root/'.agents/skills'/slug/'SKILL.md').exists())
 if n in verified:row[1:]=['VERIFIED',verified[n]]
 elif n in refs:
  row[1:]=['PARTIAL',refs[n]['repo']+' • локальный поиск по материалам, без автоматического выполнения инструкций. '+('Также проверен BM25 core.search.' if n=='UI UX Pro Max' else '')]
 elif n in plugins:
  q=Path('.agents/skills')/plugins[n];h=hashlib.sha256((q/'SKILL.md').read_bytes()).hexdigest()
  assert h in str(evidence) and (q/'LICENSE').exists()
  row[1:]=['PARTIAL',f'Установлен и прочитан {q.name}, загружен в этап. Самостоятельное выполнение полного набора не проверено. '+(q/'SOURCE').read_text()]
 elif n in ('REA','OpenMontage','SkillSpector','Lemo Opuscar'):
  row[1]='MISSING';row[2]='Только исходники. Нет проверенного полного окружения. '+note
 elif n=='Grill-me':row[2]='Локальный SKILL.md проверен. Интерактивная сессия не запускалась.'
 elif n=='Agent Skills':row[2]='Адаптация vercel-react-best-practices. Нет рабочего React-проекта для теста.'
 elif n=='HyperFrames':row[2]='Локальные инструкции для проектирования сцен. CLI не установлен.'
 elif n=='FreeLLM API':row[2]='Только клиент и имитация маршрутов. Сервер и бесплатные модели не подключены.'
 elif n in ('FLUX','Wan','LTX'):row[2]+='. Веса и пригодный GPU не подтверждены.'
 elif n=='GSAP':row[2]+='. Условия встраивания в видеоредактор не подтверждены.'
 elif n=='vidIQ':row[2]='Коннектор виден, расход кредитов запрещён.'
 elif probes[n]['binary'] or probes[n]['python']:print('inspect',n,probes[n])
 if n in routes and n not in verified:
  owner,src,dest,task=routes[n]
  row[1:]=['PARTIAL',f'{owner} • {task} • {dest}. Ручное применение инструкции, без автономного исполнения.']
 if row[1]=='MISSING' and note.startswith('https://'):row[2]+=' • Исполнение не проверено.'
Path('checks/components.json').write_text(json.dumps(probes,indent=2))
c=collections.Counter(x[1] for x in rows);print(c)
Path('AUDIT_64.md').write_text(f"""# ERR • 64 компонента
Проверено в доступной среде. VERIFIED {c['VERIFIED']} • PARTIAL {c['PARTIAL']} • без подключения {c['MISSING']+c['BLOCKED']} (MISSING {c['MISSING']}, BLOCKED {c['BLOCKED']}).

См. ALTERNATIVES.md и tools/RUN.md. VERIFIED означает проверку конкретной функции, PARTIAL отмечает ограниченный адаптер или поднабор инструкций. Отсутствующие пакеты проверены по наличию команд, модулей Python и инструкций, а также по ранее собранным сведениям. Отсутствие подключения не доказывает несовместимость. Для моделей отдельно требуются лицензии на веса и ресурсы. Неизвестные скрипты не запускались. Не все доступные в интернете бесплатные решения проверены на совместимость. Тесты Seed относятся к общему рабочему окружению, данные проектов не переносились.

|Компонент|Статус|Проверка или ограничение|
|---|---|---|
"""+''.join('|'+'|'.join(x)+'|\n' for x in rows))
