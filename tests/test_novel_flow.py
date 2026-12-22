"""Real alternatives, independent of CLI storage and optional dependencies."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).resolve().parents[1]/'src/translation_project'/'novel_flow.py'
if not SCRIPT.exists():
    SCRIPT = Path(__file__).with_name('novel_flow.py')
flow = runpy.run_path(str(SCRIPT))['flow']
MD = 'Abertura.\n\n![Capa](a.png)\n\nFim.\n'
PIC = dict(source='a.png', localized='b.png', caption='A chave', mode='C')


def run(key='5.2', value='A', *, extra=None, **chapter):
    c = dict(volume='01', number=3, markdown=MD, illustrations=[PIC], reviewed=True,
             approved=True, unit='u3', source='鍵')
    c.update(chapter)
    original = deepcopy(c)
    result = flow({key:value, **(extra or {})}, {}, c)
    assert original == c
    assert len(result['checks']) == 14
    assert result['scope']['advance'] == (not result['blockers'])
    return result


def decision(key, value, **kw):
    return run(key,value,**kw)['decisions'][key]


class FlowTest(unittest.TestCase):
    def test_placement(self):
        for code,slot in zip('ABCD', ('original','volume_start','volume_end','folder')):
            with self.subTest(code=code):
                r = run('5.1',code,extra={'5.2':'A'})
                plan = r['decisions']['5.1']
                self.assertEqual(plan['placement'],slot)
                self.assertEqual(r['markdown'],MD if code=='A' else MD.replace('![Capa](a.png)\n',''))
                if code in 'BC':
                    self.assertEqual(plan[slot],'![Capa](a.png)')
                if code=='D':
                    self.assertEqual(plan['assets'][0]['destination'],'illustrations/V01-C03-001-a.png')

    def test_illustrations(self):
        self.assertEqual(run()['markdown'], MD)
        self.assertIn('![Capa](b.png)', run('5.2','B')['markdown'])
        for code in 'CD':
            self.assertIn('![Capa](a.png)\n\nA chave',run('5.2',code)['markdown'])
        for code in 'BCD':
            r = run('5.2',code,illustrations=[{'source':'a.png'}])
            self.assertTrue(r['blockers'])
            self.assertEqual(r['markdown'],MD)
        self.assertTrue(run('5.2','A',illustrations=[{'source':'missing.png'}])['blockers'])
        self.assertEqual(run('5.2','B',illustrations=[dict(PIC,has_text=False)])['markdown'],MD)
        text = '~~~markdown\n![exemplo](a.png)\n~~~\n![Arte](<file 1.png>)'
        blocks = [dict(kind='image',source='file 1.png',localized='livro em pt.png')]
        self.assertEqual(run('5.2','B',markdown=text,illustrations=[],blocks=blocks)['markdown'],
                         text.replace('file 1.png','livro em pt.png'))

    def test_restoration(self):
        complex_image = dict(PIC,complex=True)
        for code,policy in zip('ABCD', ('conservative','structural','approval','none')):
            r = run('5.3',code,illustrations=[complex_image])
            self.assertEqual(r['decisions']['5.3']['policy'],policy)
            self.assertEqual(bool(r['blockers']),code!='B')
        self.assertFalse(run('5.3','C',illustrations=[dict(complex_image,approved=True)])['blockers'])
        self.assertFalse(run('5.3','D',extra={'5.2':'C'})['blockers'])
        self.assertTrue(run('5.3','D',extra={'5.2':'D'},illustrations=[dict(PIC, mode='B')])['blockers'])

    def test_no_intervention(self):
        def blocked(**kw):
            return run('5.3','D',**kw)['blockers']
        self.assertFalse(blocked(illustrations=[],markdown='Sem gravura.'))
        self.assertFalse(blocked(illustrations=[dict(PIC,has_text=False)]))
        self.assertTrue(blocked(illustrations=[dict(PIC,prelocalized=True)]))
        self.assertTrue(blocked(illustrations=[dict(PIC,approved=True)]))
        ready = dict(PIC,approved=True,prelocalized=True)
        r = run('5.3','D',illustrations=[ready])
        self.assertFalse(r['blockers'])
        self.assertEqual(r['decisions']['5.3']['interventions'],[])
        self.assertIn('b.png',r['markdown'])
        for invalid in ('','../x.png','%2e%2e/test.png','a.png','%61.png','https://e.test'):
            self.assertTrue(blocked(illustrations=[dict(ready,localized=invalid)]))

    def test_divergences(self):
        rows = [dict(ja='一つ',en='two'),dict(ja='一',en='one',relevant=False)]
        self.assertEqual(decision('6.1','A',divergences=rows)['investigate'],rows[:1])
        self.assertEqual(decision('6.1','B',divergences=rows)['ask'],rows[:1])
        self.assertTrue(run('6.1','B',divergences=rows)['blockers'])
        self.assertEqual(decision('6.1','C',divergences=rows)['report'],rows)
        self.assertTrue(run('6.1','A',divergences=[dict(ja='一')])['blockers'])

    def test_terms(self):
        tables = dict(own_glossary={'a':'A'},glossary={'b':'B'},official={'c':'C'})
        for code,keys in zip('ABCD',['a','b','c','abc']):
            result = decision('6.2',code,**tables)
            self.assertEqual(set(result['references']),set(keys))
        tables['glossary']['a']='outro'
        result = decision('6.2','D',**tables)
        self.assertNotIn('a',result['references'])
        self.assertIn('a',result['conflicts'])
        self.assertTrue(run('6.2','B')['blockers'])

    def test_ambiguity(self):
        a = dict(text='k',alternatives=['p','q'],affects_meaning=True)
        self.assertEqual(decision('6.3','A',ambiguities=[a])['preserve'],['k'])
        self.assertEqual(decision('6.3','B',ambiguities=[a])['ask'],[a])
        self.assertEqual(decision('6.3','C',ambiguities=[a])['alternatives'],[a])
        self.assertFalse(run('6.3','B',ambiguities=[dict(a,affects_meaning=False)])['blockers'])

    def test_agents(self):
        for code,n in zip('ABCD',[1,3,3,1]):
            d = decision('7.1',code)
            self.assertEqual(len(d['tasks']),n)
            self.assertTrue(all(t['unit']=='u3' for t in d['tasks']))
            self.assertEqual(d['compare_after_freeze'],code=='C')
        self.assertEqual(len(decision('7.1','D',complex=True)['tasks']),3)

    def test_approval(self):
        for code in 'ABCD':
            self.assertFalse(run('7.2',code,reviewed=False)['scope']['advance'])
            r = run('7.2',code,approved=False)
            self.assertEqual(bool(r['blockers']),code=='A')
            r = run('7.2',code,approved=False,end_volume=True,important=True)
            self.assertEqual(bool(r['blockers']),code!='D')

    def test_reports(self):
        records = [{'text':'uma'}, {'text':'duas','relevant':False}]
        def report(code):
            return decision('7.3',code,decisions=records)['report']
        self.assertIsNone(report('A'))
        self.assertEqual(report('B')['decisions'],['uma'])
        self.assertEqual(report('C')['decisions'],records)
        self.assertEqual(report('D'),dict(original='鍵',translation=MD.replace('a.png','b.png')))
        self.assertTrue(run('7.3','D',source='')['blockers'])

    def test_questions(self):
        light = dict(text='?',significant=False)
        high = dict(text='!',significant=True)
        solved = dict(high,decision='x',evidence='p. 5')
        self.assertEqual(decision('7.4','A',questions=[light,high])['ask'],[light,high])
        self.assertEqual(decision('7.4','B',questions=[light,high])['ask'],[high])
        d = decision('7.4','C',questions=[solved,light])
        self.assertEqual(d['ask'],[light])
        self.assertEqual(d['log'],[solved])

    def test_glossary(self):
        term = dict(source='a',target='A')
        self.assertEqual(decision('8.1','A',terms=[term])['updates'],{'a':'A'})
        self.assertEqual(decision('8.1','B',terms=[term])['proposals'],[term])
        self.assertEqual(decision('8.1','B',terms=[dict(term,approved=True)])['updates'],{'a':'A'})
        self.assertEqual(decision('8.1','C',terms=[term],glossary={'b':'B'})['glossary'],{'a':'A','b':'B'})
        self.assertTrue(run('8.1','C',terms=[term],glossary={'a':'Outro'})['blockers'])

    def test_decisions(self):
        rows = [dict(text='X'),dict(text='Y',exception=True),dict(text='Z',relevant=False)]
        for code,want in [('A',rows[:2]),('B',rows[1:2]),('C',rows)]:
            self.assertEqual(decision('8.2',code,decisions=rows)['log'],want)

    def test_versioning(self):
        for code,suffix in zip('ABC',['-v002','-2026-12-22-v002','']):
            r = run('8.3',code,version=2,date='2026-12-22')
            d = r['decisions']['8.3']
            self.assertEqual(d['filename'],'V01-C03'+suffix+'.md')
            self.assertEqual(d['overwrite'],code=='C')
            self.assertEqual(bool(d['history']),code=='C')
            self.assertEqual(d['sha256'],hashlib.sha256(r['markdown'].encode()).hexdigest())
        self.assertTrue(run('8.3','A',number='../x')['blockers'])

    def test_memory(self):
        rows = [dict(order=1,relevant=True,id='a',text='a-text'),
                dict(order=2,selected=True,id='b'),dict(order=1,relevant=True,authorized=True,id='c')]
        forbidden = [dict(order=k,selected=True,authorized=True,relevant=True,text='SECRET')
                     for k in (None,3,4,True,'bad',-1)]
        forbidden.append(dict(order=1,unit='u3',selected=True,text='SECRET'))
        forbidden.append(dict(order=1,volume=2,number=5,selected=True,text='SECRET'))
        for code,ids in [('A','abc'), ('B','b'), ('C','bc')]:
            r = run('8.4',code,memory=rows+forbidden,order=3)
            self.assertEqual(''.join(row['id'] for row in r['memory']),ids)
            self.assertNotIn('SECRET',json.dumps(r))
            if code=='C':
                self.assertEqual(r['decisions']['8.4']['requests'],['a'])
                self.assertNotIn('a-text',json.dumps(r))
        rows = [dict(volume='01',number=i,selected=True) for i in (2,3,4)]
        self.assertEqual(run('8.4','B',memory=rows)['memory'],rows[:1])

    def test_cli(self):
        cli = [sys.executable,'-I','-S','-B','-X','utf8',str(SCRIPT)]
        req = dict(choices={'5.2':'A'},chapter=dict(markdown='あ',number=1,volume=1))
        p = subprocess.run(cli,input=json.dumps(req),capture_output=True,encoding='utf-8',check=True)
        self.assertEqual(json.loads(p.stdout)['markdown'],'あ')
        self.assertEqual(subprocess.run(cli+['--help'],capture_output=True).returncode,0)
        with self.assertRaises(ValueError):
            run('7.3','Z')


if __name__ == '__main__':
    unittest.main()
