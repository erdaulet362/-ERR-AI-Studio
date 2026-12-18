"""Verify installed production contracts and sample real offline workloads."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib

import yaml

STUDIO = Path(__file__).resolve().parents[1]
ROOT = STUDIO.parent
TOOLS = STUDIO / 'tools'
REFERENCE_PACKS = ('caveman', 'skill-napkin', 'taste-skill')
ACTUAL_CHECKS = {
    'jms-quality-reviewer': ['shot-motion'],
    'jms-economy-auditor': ['ledger'],
    'watch': ['watch'],
    'video-reference-learning': ['watch', 'shot-motion'],
    'markitdown-local': ['docs'],
    'seed-studio': ['seed'],
    'hyperframes': ['hyperframes-lint'],
    'hyperframes-cli': ['hyperframes-lint'],
    'hyperframes-animation': ['title-playback'],
    'agent-browser': ['title-playback'],
    'media-use': ['watch', 'shot-motion'],
    'theme-factory': ['title-playback'],
    'verification-before-completion': ['artifact-validation'],
    'vercel-react-best-practices': ['artifact-validation'],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def skill_record(path):
    raw = path.read_bytes()
    frontmatter = re.fullmatch(r'---\r?\n(.*?)\r?\n---\r?\n(.*)', raw.decode(), re.S)
    require(frontmatter is not None, f'Missing frontmatter: {path}')
    header, body = frontmatter.groups()
    metadata = yaml.safe_load(header)
    name = metadata['name']
    require(re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', name), f'Invalid name: {path}')
    require(metadata.get('description') and body.strip(), f'Empty skill: {path}')
    return {'path': str(path.relative_to(ROOT)), 'name': name, 'sha256': sha(raw)}


def contracts():
    installed = sorted((ROOT / '.agents/skills').glob('*/SKILL.md'))
    installed += sorted((STUDIO / '.agents/skills').glob('*/SKILL.md'))
    refs = sorted(p for pack in REFERENCE_PACKS for p in (TOOLS / pack).rglob('SKILL.md'))
    skills = {p: skill_record(p) for p in installed}
    require(len(skills) == len({s['name'] for s in skills.values()}), 'Duplicate installed skill names')
    require(all(p.parent.name == s['name'] for p, s in skills.items()), 'Installed skill path differs from name')
    packages = json.loads((TOOLS / 'refs.lock').read_text())
    ref_records = []
    for path in refs:
        pack, relative = str(path.relative_to(TOOLS)).split('/', 1)
        lock, = (r for r in packages.values() if r['repo'].split('/')[-1] == pack)
        info = skill_record(path)
        require(lock['files'][relative] == info['sha256'], f'Reference hash mismatch: {path}')
        ref_records.append(dict(info, status='Проверен заголовок и хеш. Справочный материал.'))
    handoffs = json.loads((STUDIO / 'runtime/minute/handoff.json').read_text())
    order = {name: i for i, name in enumerate(handoffs)}
    agents = {}
    for path in sorted((ROOT / '.codex/agents').glob('*.toml')):
        raw = path.read_bytes()
        cfg = tomllib.loads(raw.decode())
        name = cfg['name']
        require(name == path.stem and name not in agents, f'Invalid agent identity: {path}')
        skill_name = 'jms-' + name.replace('_', '-')
        spec = skills[ROOT / '.agents/skills' / skill_name / 'SKILL.md']
        pointers = re.findall(r'\$([a-z][a-z0-9-]*)', cfg['developer_instructions'])
        require(skill_name in pointers and spec['name'] == skill_name, f'Missing associated Skill: {name}')
        require(set(pointers) <= {s['name'] for s in skills.values()}, f'Unresolved Skill in {name}')
        handoff = handoffs[name]
        expected = sha(json.dumps({k: v for k, v in handoff.items() if k != 'sha'}, sort_keys=True).encode())
        require(handoff['sha'] == expected and handoff['owner'] == name, f'Invalid handoff: {name}')
        require(handoff['revision'] == sha(raw) and handoff['skill'] == skill_name, f'Stale handoff: {name}')
        require(all(dep in handoffs and handoffs[dep]['sha'] == stamp and order[dep] < order[name]
                    for dep, stamp in handoff['inputs'].items()), f'Broken dependency: {name}')
        agents[name] = dict(skill=skill_name, handoff_sha=expected, dependencies=list(handoff['inputs']),
                            status='Конфигурация и существующий handoff проверены. Отдельного вызова модели не было.')
    require(set(agents) == set(handoffs), 'Agent and handoff sets differ')
    return list(skills.values()), ref_records, agents


def execute_cases(video):
    cli = TOOLS / 'motion/node_modules/.bin/hyperframes'
    p = sys.executable
    offline = TOOLS / 'offline'
    cases = {
        'docs': (ROOT, [ROOT / '.research/bin/python', 'scripts/test_docs.py']),
        'seed': (ROOT, ['bash', 'scripts/test_seed.sh']),
        'watch': (ROOT, [p, 'scripts/watch_local.py', video, '36,62,176']),
        'shot-motion': (ROOT, [p, 'scripts/shot_motion.py', video, '4.1', '5.1',
                               '--subject', '0.05,0.75,0.95,0.96', '--control', '0.05,0.06,0.28,0.25']),
        'hyperframes-lint': (STUDIO, [offline, 'node', cli, 'lint', 'checks/title', '--json']),
        'reference-search': (STUDIO, [p, 'tools/check.py']),
        'artifact-validation': (STUDIO, [p, 'tools/verify_local.py']),
        'title-playback': (STUDIO, [p, __file__, '--playback']),
        'ledger': (STUDIO, [p, __file__, '--episode-checks', video, 'ledger']),
        'captions': (STUDIO, [p, __file__, '--episode-checks', video, 'captions']),
    }
    results = {}
    for name, (cwd, args) in cases.items():
        try:
            run = subprocess.run(list(map(str, args)), cwd=cwd, capture_output=True, text=True,
                                 timeout=60 if name == 'title-playback' else 90)
            ok = run.returncode == 0
            if ok and name == 'hyperframes-lint':
                ok = json.loads(run.stdout)['ok'] is True
            if ok and name == 'watch':
                report = Path(run.stdout.strip())
                images = re.findall(r'`(/[^`]+\.jpg)`', report.read_text())
                ok = len(images) >= 3 and all(Path(img).stat().st_size > 0 for img in images)
            if ok and name == 'shot-motion':
                ok = json.loads(run.stdout)['n'] >= 10
            results[name] = {'ok': ok, 'command': list(map(str, args)),
                             'output': (run.stdout + run.stderr)[-2100:]}
        except subprocess.TimeoutExpired as exc:
            def output(value):
                return value.decode(errors='replace') if isinstance(value, bytes) else (value or '')
            results[name] = {'ok': False, 'error': str(exc),
                             'output': (output(exc.stdout) + output(exc.stderr))[-4000:]}
        except (OSError, ValueError, KeyError) as exc:
            results[name] = {'ok': False, 'error': str(exc)}
    return results


def episode_check(video, test):
    project = ROOT / 'projects/tor'
    if test == 'ledger':
        state = json.loads((project / 'state/next_state.json').read_text())
        require(state['opening'] + sum(x['value'] for x in state['received']) == state['balance'],
                'Bank balance mismatch')
        deal = state['bookings']
        require(deal['events'] * deal['unit'] == deal['potential_revenue'] and deal['paid'] == 0,
                'Bookings and earned cash conflict')
        print('4 700 + 30 000 = 34 700; booking 90 000 unpaid')
        return
    actual = subprocess.check_output(['ffmpeg', '-loglevel', 'error', '-i', video,
                                      '-map', '0:s:0', '-f', 'srt', '-'], text=True, timeout=30)
    expected = (project / 'TOR.en.srt').read_text()
    require(actual.split() == expected.split(), 'Embedded captions differ from approved timings/text')
    require(len(re.findall(r'(?m)^\d+$', actual)) == 47, 'Subtitle count differs')
    print('47 embedded captions, exact approved text and timestamps')


def playback():
    from playwright.sync_api import sync_playwright
    import time

    start = time.monotonic()
    def mark(label):
        print(f'[title-playback +{time.monotonic()-start:.2f}s] {label}',
              file=sys.stderr, flush=True)

    d = STUDIO / 'checks/title'
    gsap = (d / 'gsap.min.js').read_text()
    html = (d / 'index.html').read_text()
    # Load the existing local library as part of the actual document, before
    # the inline timeline code. Do not depend on the previous about:blank DOM.
    tag = '<script src="gsap.min.js"></script>'
    require(html.count(tag) == 1, 'Expected exactly one local GSAP script tag')
    # Prevent an accidental HTML closing tag inside the JS source.
    library = re.sub(r'</script', lambda _: r'<\/script', gsap, flags=re.I)
    html = html.replace(tag, '<script>' + library + '</script>', 1)
    mark('playwright.start')
    with sync_playwright() as api:
        mark('chromium.launch')
        browser = api.chromium.launch(executable_path='/usr/bin/chromium',
                                      headless=True, timeout=15000)
        try:
            ctx = browser.new_context(viewport={'width': 1080, 'height': 1920}, offline=True)
            page = ctx.new_page()
            page.set_default_timeout(5000)
            page_errors = []
            page.on('pageerror', lambda error: page_errors.append(str(error)))
            mark('set_content')
            page.set_content(html, wait_until='domcontentloaded', timeout=8000)
            require(not page_errors, 'Title JavaScript error: ' + '; '.join(page_errors))
            mark('timeline.verify')
            require(page.evaluate('typeof gsap !== "undefined" && window.__timelines?.main?.duration() >= 2.99'),
                    'GSAP timeline missing or too short')
            snapshots = []
            for second in (0, 1.1, 2.6, 0):
                mark(f'seek {second}')
                frame = page.evaluate('''seconds => {
                    window.__timelines.main.pause().seek(seconds);
                    const star = document.querySelector('#star');
                    return {width: star?.getBoundingClientRect().width ?? 0,
                            transforms: Array.from(document.querySelectorAll('#star,#lake'),
                                                   element => getComputedStyle(element).transform)};
                }''', second)
                require(frame['width'] > 0 and len(frame['transforms']) == 2,
                        'Star or lake missing from composition')
                snapshots.append(tuple(frame['transforms']))
            require(not page_errors, 'Title JavaScript error: ' + '; '.join(page_errors))
            require(snapshots[0] == snapshots[-1] and len(set(snapshots)) == 3,
                    'Title seek is static or nondeterministic')
            mark('verified')
        finally:
            mark('chromium.close')
            browser.close()
    print('Chromium offline, three distinct DOM animation states and deterministic return to zero')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video', type=Path, default=ROOT / 'projects/tor/TOR-S01E01.mp4')
    parser.add_argument('--output', type=Path, default=STUDIO / 'checks/registry.json')
    parser.add_argument('--playback', action='store_true')
    parser.add_argument('--episode-checks', nargs=2)
    args = parser.parse_args()
    if args.playback:
        playback()
        return
    if args.episode_checks:
        episode_check(*args.episode_checks)
        return
    skills, refs, agents = contracts()
    outcomes = execute_cases(args.video.resolve(strict=True))
    for record in skills:
        checks = ACTUAL_CHECKS.get(record['name'], [])
        record['checks'] = checks
        record['status'] = ('Сценарий использования проверен' if checks and all(outcomes[c]['ok'] for c in checks)
                            else 'Проверена структура; отдельное исполнение не подтверждено')
    report = dict(agents=agents, skills=skills, references=refs, tests=outcomes)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf8', dir=args.output.parent, delete=False) as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    Path(f.name).replace(args.output)
    print(f'{len(agents)} агентов, {len(skills)} Skills, {len(refs)} справочных файлов')
    print(f'{sum(x["ok"] for x in outcomes.values())}/{len(outcomes)} проверок')
    if not all(x['ok'] for x in outcomes.values()):
        print('Ошибки: ' + ', '.join(k for k, v in outcomes.items() if not v['ok']), file=sys.stderr)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
