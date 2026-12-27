"""Compose a Markdown proof from a reviewed translation sheet and a saved catalog."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
from functools import lru_cache

LANG = "pt"


@lru_cache(None)
def module(name):
    return runpy.run_path(str(Path(__file__).with_name(name+'.py')))


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def compose(result, chapter):
    require(not result.get('pending') and not result.get('conflicts'), 'resolve pending preferences')
    choices, details = result['novel'], result['details']
    require(choices.keys()==module('novel_catalog')['CATALOG'].keys(),'incomplete settings')
    text = module('novel_text')['render'](choices,details,chapter)
    out = module('novel_flow')['flow'](choices,details,dict(chapter,markdown=text['markdown']))
    out.update(filename=text['filename'],notes=text['notes'],selections=text['selections'],
               instructions=text['instructions'],title=text['title'])
    out['checks'] = [dict(id=s.split(' · ')[0],status='blocked',message=s)
                     for s in text['checks']] + out['checks']
    out['blockers'] = text['checks'] + out['blockers']
    if out['blockers']:
        out['scope']['advance']=False
    return out


def export(proof, chapter, folder, sources):
    """Write a self-contained unit in a dedicated local directory, never to the source."""
    import os
    import tempfile
    import shutil
    from urllib.parse import unquote
    require(not proof['blockers'] and proof['scope']['advance'], 'pending review or approval')
    decisions = proof['decisions']
    version = decisions['8.3']
    log = version['history']
    require(not folder.is_symlink(), 'output symlink')
    folder = folder.resolve()
    sources = sources.resolve()
    folder.mkdir(parents=True,exist_ok=True)
    require(folder != sources, 'separate output required')
    target = folder / Path(version['filename']).stem
    require(not target.is_symlink(), 'destination symlink')
    previous = []
    if target.exists():
        require(version['overwrite'] and target.is_dir(), 'existing version')
        history = target / log
        require(history.is_file() and not history.is_symlink(), 'unknown output')
        previous = [json.loads(x) for x in history.read_text(encoding='utf-8').splitlines()]
        require(previous and previous[-1]['unit']==proof['scope']['unit'], 'unit changed')
        expected = previous[-1]['files']
        require(not any(path.is_symlink() for path in target.rglob('*')), 'unexpected link')
        actual = fingerprints(target,log)
        require(actual==expected, 'local edits, preserve existing edition')
    temp = Path(tempfile.mkdtemp(dir=folder))
    try:
        def add(name,data):
            path = temp / name
            require(not Path(name).is_absolute() and '..' not in Path(name).parts
                    and path.resolve().is_relative_to(temp) and not path.exists(), 'invalid or duplicate output')
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
        add(proof['filename'],proof['markdown'].encode())
        for part in ('volume_start','volume_end'):
            body=decisions['5.1'][part]
            if body:
                add(part+'.md',(body+'\n').encode())
        moved=decisions['5.1']['assets']
        images=decisions['5.2']['images']
        seen=set()
        for item in moved or images:
            rel=unquote(item['source'] if moved else item['image'])
            src=(sources/rel).resolve()
            require(not Path(rel).is_absolute() and src.is_relative_to(sources)
                    and not src.is_relative_to(folder) and src.is_file()
                    and src.suffix.lower() in ('.png','.jpg','.jpeg','.gif','.webp','.avif'),
                    'missing or unauthorized image')
            dest=item['destination'] if moved else rel
            if dest not in seen:
                add(dest,src.read_bytes())
                seen.add(dest)
        def record(name,value):
            add(name,(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
        if moved:
            record('illustrations/index.json',moved)
        if decisions['7.3']['report'] is not None:
            record('review.json',decisions['7.3']['report'])
        if decisions['6.1']['report']:
            record('divergences.json',decisions['6.1']['report'])
        if decisions['6.3']['alternatives']:
            record('ambiguities.json',decisions['6.3']['alternatives'])
        record('terms.json',decisions['8.1']['glossary'])
        record('decisions.json',dict(editorial=decisions['8.2'],questions=decisions['7.4']['log']))
        require(hashlib.sha256((temp/proof['filename']).read_bytes()).hexdigest()==version['sha256'],'changed text')
        if log:
            from datetime import datetime,timezone
            previous.append(dict(unit=proof['scope']['unit'],at=datetime.now(timezone.utc).isoformat(),
                                 files=fingerprints(temp,log),changes=decisions['8.2']['log']))
            add(log,(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in previous)).encode())
        if target.exists():
            require(log and fingerprints(target,log)==expected,'output changed')
            backup=Path(tempfile.mkdtemp(dir=folder))/'old'
            os.rename(target,backup)
            try:
                os.rename(temp,target)
            except Exception:
                os.rename(backup,target)
                raise
            shutil.rmtree(backup.parent)
        else:
            os.rename(temp,target)
        return str(target / proof['filename'])
    finally:
        if temp.exists():
            shutil.rmtree(temp)


def fingerprints(root,ignore):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file() and p!=root/ignore}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--project','--projeto',type=Path)
    parser.add_argument('--manual',action='store_true')
    parser.add_argument('--lang',choices=('pt','en'),default=LANG)
    parser.add_argument('--chapter',type=Path)
    for option in ('--source','--draft','--evidence'):
        parser.add_argument(option,type=Path)
    parser.add_argument('--menu',action='store_true')
    parser.add_argument('--scope',choices=('project','volume','chapter','page','task'),default='project')
    parser.add_argument('--unit')
    parser.add_argument('--out',type=Path,help='Explicit export folder. Omit for a JSON preview.')
    args=parser.parse_args(argv)
    try:
        if args.menu and not args.project:
            require(not args.out and not args.chapter,'menu only')
            print(module('novel_catalog')['menu'](lang=args.lang))
            return 0
        require(args.project is not None,'--project required')
        cfg=module('configure')
        path=args.project/('CONFIG.md' if args.manual else 'projeto.json')
        raw=cfg['read'](path)
        require(raw, 'save the project first')
        data=cfg['manual'](raw)[2] if args.manual else cfg['parse'](raw)
        current=data['convencoes']['configuracao']
        settings=current['settings'].copy()
        if args.scope!='project':
            require(args.unit, 'specify --unit')
            override=current['overrides'][args.scope+'/'+args.unit]
            settings.update(override['settings'])
        else:
            require(not args.unit, 'specify --scope')
        selected={k[3:]:v for k,v in settings.items() if k.startswith('ln:')}
        choices,details=module('novel_setup')['separate'](selected)
        require(choices and settings['kind'] in ('light_novel','novel','web_novel'),'confirm novel preferences')
        if args.menu:
            require(not args.out and not args.chapter,'menu only')
            print(module('novel_catalog')['menu'](choices,args.lang))
            return 0
        require(args.chapter, '--chapter required')
        chapter=cfg['parse'](args.chapter.read_bytes())
        if args.scope!='project':
            require(str(chapter.get('volume' if args.scope=='volume' else 'unit',''))==args.unit,'scope mismatch')
        else:
            require(not any(str(chapter.get('volume' if k.startswith('volume/') else 'unit',''))==k.split('/',1)[1]
                            for k in current['overrides']), 'select the saved exception explicitly')
        proof=compose(dict(novel=choices,details=details),chapter)
        proof['revision']=current['revision']
        hybrid=module('hybrid')
        unit=proof['scope']['unit']
        effective=hybrid['effective'](current,unit,chapter.get('volume'))
        if effective.get('review')=='hybrid' or settings.get('review')=='hybrid':
            require(settings==effective,'select the saved V4 scope')
            workflow=hybrid['plan'](settings)
            proof['decisions']['7.1']=dict(workflow,tasks=[dict(t,unit=unit) for t in workflow['tasks']])
            if args.source and args.draft:
                expected=hybrid['template'](data,settings,unit,args.source.read_bytes(),
                                            args.draft.read_bytes(),proof['markdown'].encode())
                proof['evidence']=expected
                if args.evidence:
                    hybrid['verify'](expected,cfg['parse'](args.evidence.read_bytes()),proof['markdown'].encode())
            if not (args.source and args.draft and args.evidence):
                proof['scope']['advance']=False
                proof['blockers'].append('V4: --source --draft --evidence')
        if args.out:
            require('md' in settings['formats'], 'Markdown output not requested')
            require(cfg['read'](path)==raw,'configuration changed')
            proof['written']=export(proof,chapter,args.out,args.chapter.parent)
        print(cfg['dump'](proof),end='')
        return int(bool(proof['blockers']))
    except (ValueError,OSError,TypeError,KeyError,AttributeError,IndexError) as e:
        parser.error(str(e))


if __name__=='__main__':
    import sys
    # Isolated Python ignores PYTHONUTF8 on redirected Windows streams.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    raise SystemExit(main())
