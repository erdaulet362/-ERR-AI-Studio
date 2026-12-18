"""Generate on-demand stage briefs for the existing production roles."""
from pathlib import Path as P
import sys
def local(n):return '.agents/skills/'+n+'/SKILL.md'
def shared(n):return '../'+local(n)
routes={
'Napkin':('continuity_editor','tools/skill-napkin/SKILL.md','.agents/napkin.md','Свести повторы ошибок и назначить проверки'),
'Caveman':('showrunner','tools/caveman/SKILL.md','checks/brief.md','Краткая сводка без потери условий'),
'Grill-me':('showrunner',shared('grill-me'),'checks/review.md','Выбор отдельного теста по ограничениям владельца'),
'Matt Pocock Skills':('showrunner',local('writing-for-agents'),'tools/RUN.md','Указать контекст, вход и выход этапов'),
'ECC':('story_writer',local('article-writing'),'checks/EDIT.md','Заметка о паузе у озера'),
'Humanizer':('story_writer',local('humanizer'),'checks/EDIT.md','Заменить пассивную конструкцию в вопросе'),
'Marketing Skills':('youtube_packager',local('copy-editing'),'checks/EDIT.md','Проверить имена, сократить анонс без спойлера'),
'Ponytail':('final_critic',local('ponytail-review'),'checks/review.md','Проверка границ аудиобуфера'),
'Taste':('art_director','tools/taste-skill/type/SKILL.md','checks/review.md','Сравнить заголовок в трёх размерах'),
'Impeccable':('animation_director','tools/impeccable/animate.md','checks/title/index.html','Один центр движения, читаемый текст'),
'Awesome DESIGN.md':('art_director','tools/awesome-design-md/linear.app/DESIGN.md','checks/title/index.html','Проверить интервал заголовка'),
'HyperFrames':('editor_renderer',shared('hyperframes'),'checks/lint.json','Проверить композицию и перемотку'),
'Agent Skills':('editor_renderer',shared('vercel-react-best-practices'),'checks/react.json','Сравнить повторный SSR'),
'UI UX Pro Max':('animation_director','tools/ui-ux-pro-max-skill/data/ux-guidelines.csv','checks/title/index.html','Проверить длительность движения'),
'Anthropic Skills':('art_director',local('theme-factory'),'checks/title/index.html','Применить палитру'),
'Superpowers':('quality_reviewer',local('verification-before-completion'),'tools/verify_local.py','Проверить файл перед итоговой оценкой')}
def brief(role):
 for name,(owner,source,dest,task) in routes.items():
  if owner==role:
   assert P(source).is_file() and P(dest).stat().st_size
   yield f'{name} • {task} • {source} → {dest}'
if __name__=='__main__':
 for role in sorted(set(r[0] for r in routes.values())):
  if not sys.argv[1:] or role in sys.argv[1:]:print(role,*brief(role),sep='\n  ')
