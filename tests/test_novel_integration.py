"""Exercise the saved preferences, CLI, local output and version history."""
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
LIB=ROOT/'src/translation_project'
CAT=runpy.run_path(str(LIB/'novel_catalog.py'))
BASE={'work':'Night','edition':'1','profile':'light_novel','review_profile':'custom','answers':{
    'source_language':'ja','target_language':'pt-BR','delivery':'text','formats':['md']},
    'confirm':True}


class NovelIntegration(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.project=self.root/'work'
        self.sheet=self.root/'chapter.json'
        self.chapter={'number':1,'volume':1,'title':'Chuva','unit':'C01',
                      'blocks':[{'kind':'dialogue','speaker':'Yui','text':'Oi!'}],
                      'reviewed':True,'approved':True}
        self.out=self.root/'result'

    def cli(self,cmd,*args,code=0):
        p=subprocess.run([sys.executable,'-IBS',str(LIB/(cmd+'.py')),'--project',str(self.project),
                          *map(str,args)],capture_output=True,encoding='utf-8')
        self.assertEqual(p.returncode,code,p.stderr or p.stdout[:200])
        if code!=2:
            return p.stdout if '--menu' in args else json.loads(p.stdout)

    def configure(self,request,*args,code=0):
        file=self.root/'prefs.json'
        file.write_text(json.dumps(request),encoding='utf-8')
        return self.cli('configure','--request',file,*args,code=code)

    def compose(self,*args,code=0):
        self.sheet.write_text(json.dumps(self.chapter),encoding='utf-8')
        return self.cli('novel','--chapter',self.sheet,*args,code=code)

    def hybrid(self, **options):
        return dict(BASE,answers=dict(BASE['answers'],review='hybrid',agents='parallel',
                    translator='A',semantic_reviewer='B',literary_reviewer='C',**options))

    def test_default_requires_evidence(self):
        request = dict(BASE)
        del request['review_profile']
        preview = self.configure(request, '--apply')
        self.assertEqual(preview['novel']['7.1'], 'C')
        self.assertEqual(preview['settings']['post_edit'], 'v11plus')
        self.assertIn('V4: --source --draft --evidence', self.compose(code=1)['blockers'])
        self.compose('--out', self.out, code=2)
        self.assertFalse(self.out.exists())

    def test_named_review_and_agent_choice(self):
        request = dict(BASE, novel={'7.1':'A'})
        del request['review_profile']
        self.assertEqual(self.configure(request, '--apply')['settings']['review'], 'final')
        self.configure(dict(review_profile='implicit', novel={'7.1':'A'}), code=2)
        result = self.configure(dict(review_profile='implicit', confirm=True), '--apply')
        self.assertEqual(result['novel']['7.1'], 'C')
        self.assertEqual(result['settings']['post_edit'], 'v11c')
        self.assertEqual(self.cli('configure')['settings'], result['settings'])

    def test_post_edit_export(self):
        req=self.hybrid(post_edit='v6')
        plan=self.configure(req,'--apply')['review_plan']
        self.assertEqual(plan,self.cli('configure')['review_plan'])
        self.assertIn('cross_unit',plan['finish'])
        self.assertNotIn('screen_names',plan['finish'])
        source,draft,record=[self.root/n for n in ('ja.txt','translation.md','checks.json')]
        source.write_bytes('やあ！'.encode())
        draft.write_bytes(b'Oi!')
        args=['--source',source,'--draft',draft]
        evidence=self.compose(*args,code=1)['evidence']
        for row in evidence['readings'].values():
            for key in row['findings']:
                row['findings'][key]='Greeting'
        evidence.update(technical='Markdown',consolidation='Keep greeting',final_review=True)
        guard=evidence['post_edit']
        def attempt(code):
            record.write_text(json.dumps(evidence),encoding='utf8')
            self.compose(*args,'--evidence',record,'--out',self.out,code=code)
        attempt(2)
        for key in guard['checks']:
            guard['checks'][key]='Greeting preserved'
        guard['terms']={'Oi!':2}
        attempt(2)
        guard['terms']={'Oi!':1}
        guard['final']='stale'
        attempt(2)
        self.assertFalse(self.out.exists())
        guard['final']=evidence['final']
        attempt(0)

    def test_post_edit_speakers(self):
        h=runpy.run_path(str(LIB/'hybrid.py'))
        settings=dict(self.hybrid(post_edit='v6')['answers'],kind='subtitles',review_intensity='strict')
        raw=b'[N] Hello!'
        expected=h['template'](dict(obra='O',versao='1'),settings,'C1',b'source',b'copy',raw)
        guard=expected['post_edit']
        guard['speaker_exceptions']={'4':''}
        self.assertIn('screen_names',guard['checks'])
        data=json.loads(json.dumps(expected))
        post=data['post_edit']
        post['terms']={'Hello':1}
        post['checks']=dict.fromkeys(post['checks'],'Checked frame 4')
        with self.assertRaises(ValueError):
            h['_post_edit'](expected,data,raw)
        post['speaker_exceptions']['4']='Abbreviation at cut'
        h['_post_edit'](expected,data,raw)

    def test_hybrid_interview(self):
        req=self.hybrid()
        del req['answers']['translator']
        self.assertIn('translator',self.configure(req)['pending'])
        self.configure(req,'--apply',code=2)
        req['answers']['translator']=' b '
        self.configure(req,'--apply',code=2)
        req['answers'].update(translator='T',agents='single')
        self.configure(req,'--apply',code=2)
        self.assertFalse(self.project.exists())

    def test_hybrid_delivery(self):
        source,draft,record=[self.root/n for n in ('ja.txt','translation.md','checks.json')]
        source.write_bytes('やあ！'.encode())
        draft.write_bytes('Oi!'.encode())
        req=self.hybrid(review_intensity='strict')
        req['answers']['dialogue']='dash'
        result=self.configure(req,'--apply')
        self.assertEqual(result['review_plan'],self.cli('configure')['review_plan'])
        args=['--source',source,'--draft',draft]
        proof=self.compose(*args,code=1)
        self.assertFalse(proof['scope']['advance'])
        self.assertEqual([t['agent'] for t in proof['decisions']['7.1']['tasks']],list('ABC'))
        self.compose('--out',self.out,code=2)
        self.assertFalse(self.out.exists())
        evidence=proof['evidence']
        evidence.update(technical='Markdown checked',consolidation='Keep greeting',final_review=True)
        args+=['--evidence',record,'--out',self.out]
        def save():
            record.write_text(json.dumps(evidence),encoding='utf8')
        save()
        self.compose(*args,code=2)
        for row in evidence['readings'].values():
            self.assertEqual(len(row['findings']),3)
            for key in row['findings']:
                row['findings'][key]='Short informal greeting preserved'
        save()
        self.chapter['unit']='C02'
        self.compose(*args,code=2)
        self.chapter['unit']='C01'
        self.chapter['blocks'][0]['text']='Olá!'
        self.compose(*args,code=2)
        self.chapter['blocks'][0]['text']='Oi!'
        draft.write_bytes(b'changed')
        self.compose(*args,code=2)
        draft.write_bytes('Oi!'.encode())
        self.assertFalse(self.out.exists())
        path=Path(self.compose(*args)['written'])
        self.assertIn('— Oi!',path.read_text(encoding='utf8'))
        self.assertEqual(path.read_bytes(),proof['markdown'].encode())

    def test_hybrid_legacy_scope(self):
        self.configure(BASE,'--apply')
        saved=self.cli('configure')['settings']
        self.assertNotIn('translator',saved)
        self.configure(dict(scope='chapter',unit='C01',confirm=True,
                            answers=self.hybrid()['answers']),'--apply')
        self.compose('--out',self.out,code=2)
        self.compose('--scope','chapter','--unit','C01',code=1)
        self.cli('configure','--rollback','1','--apply')
        self.assertEqual(saved,self.cli('configure')['settings'])
        self.compose('--out',self.out)

    def test_menu_and_export(self):
        cfg=self.configure(dict(BASE,mode='advanced'),'--apply')
        self.assertEqual(len(cfg['novel']),31)
        menu=self.cli('novel','--menu')
        self.assertEqual(menu.count('★'),31)
        self.assertEqual(sum(s.startswith('- ') for s in menu.splitlines()),111)
        proof=self.compose('--out',self.out)
        path=Path(proof['written'])
        self.assertEqual(path.name,'01 - Chuva.md')
        self.assertIn('「Oi!」',path.read_text(encoding='utf-8'))
        self.assertEqual(path.parent.name,'V01-C01-v001')
        self.compose('--out',self.out,code=2)
        self.chapter['version']=2
        self.assertIn('v002',self.compose('--out',self.out)['written'])

    def test_scope_history(self):
        self.configure(BASE,'--apply')
        self.configure(dict(scope='chapter',unit='C01',novel={'3.1':'D'},confirm=True),'--apply')
        self.compose(code=2)
        self.assertIn('Yui: [Oi!]',self.compose('--scope','chapter','--unit','C01')['markdown'])
        self.cli('configure','--rollback','1','--apply')
        self.assertIn('「Oi!」',self.compose()['markdown'])

    def test_history_safeguard(self):
        self.configure(dict(BASE,novel={'8.3':'C','7.3':'A'}),'--apply')
        first=Path(self.compose('--out',self.out)['written'])
        self.assertFalse((first.parent/'review.json').exists())
        self.chapter['blocks'][0]['text']='Olá!'
        self.compose('--out',self.out)
        self.assertEqual(len((first.parent/'V01-C01.history.jsonl').read_text().splitlines()),2)
        self.assertIn('Olá!',first.read_text(encoding='utf-8'))
        first.write_text('manual',encoding='utf-8')
        self.compose('--out',self.out,code=2)
        self.assertEqual(first.read_text(),'manual')

    def test_unresolved(self):
        preview=self.configure(dict(BASE,novel={'3.1':'E'}))
        self.assertIn('ln:detail:3.1',preview['pending'])
        self.configure(dict(BASE,novel={'3.1':'Z'}),'--apply',code=2)
        self.configure(dict(BASE,novel={'3.1':'E'},details={'3.1':'{speaker} > {text}'}),'--apply')
        self.assertIn('Yui > Oi!',self.compose()['markdown'])
        self.chapter['reviewed']=False
        self.compose('--out',self.out,code=2)
        self.assertFalse(self.out.exists())

    def test_assets(self):
        self.configure(dict(BASE,novel={'5.1':'D','8.3':'B'}),'--apply')
        self.chapter.update(date='2026-12-22')
        self.chapter['blocks'].append(dict(kind='image',source='a.png',localized='b.png'))
        self.compose('--out',self.out,code=2)
        (self.root/'b.png').write_bytes(b'fixture')
        path=Path(self.compose('--out',self.out)['written'])
        self.assertIn('2026-12-22',str(path))
        self.assertEqual(next((path.parent/'illustrations').glob('*.png')).read_bytes(),b'fixture')

    def test_draft_and_import(self):
        req=dict(BASE,novel={'3.1':'B','2.1':'B'})
        self.configure(req,'--save-draft')
        self.configure(dict(confirm=True,novel={'1.2':'B'}),'--resume','--apply')
        saved=self.cli('configure')
        self.assertEqual(saved['novel']['3.1'],'B')
        self.project=self.root/'second'
        new=self.configure({**BASE,'import':{'settings':saved['settings'],'keys':['ln:3.1']}},'--apply')
        self.assertEqual(new['novel']['3.1'],'B')
        self.assertEqual(new['novel']['2.1'],'A')
