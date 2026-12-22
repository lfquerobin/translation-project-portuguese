"""Synthetic editorial examples for all seventeen textual questions."""
from copy import deepcopy
from pathlib import Path
import runpy
import unittest

PATH = Path(__file__).resolve().parents[1]/'src/translation_project'/'novel_text.py'
if not PATH.exists() and 'src/translation_project' in PATH.parts:
    PATH = Path(__file__).with_name('novel_text.py')
render = runpy.run_path(str(PATH))['render']

DETAILS = {'1.1':'Prosa fragmentada como um diário.', '3.1':'{speaker} — «{text}»',
           '3.2':'_{text}_', '4.3':'# {title} · capítulo {number}', '4.4':'cap-{number}.md'}

VARIANTS = {
    '1.1':['Ao soar o sino, ela se virou.', 'Ela se virou quando o sino tocou.',
           'Soou o sino. Ela se virou.', 'Sino. Ela se vira.'],
    '1.2':['Ocê ouviu?', 'A senhora ouviu?', 'Ouviu aí?', 'Você ouviu?'],
    '1.3':['Pisava em ovos.', 'Media cada passo.', 'Andava cheio de dedos.'],
    '2.1':['Aoi-sensei', 'professora Aoi', 'mestra Aoi'],
    '2.2':['Kato Mei', 'Mei Kato', 'Mei Katô'],
    '2.3':['Shin', 'Shin’ichi', 'Sean', 'Chin'],
    '2.4':['Ordem da Lua', '月の会', 'Círculo Lunar', 'Tsuki no Kai'],
    '2.5':['Onigiri.', 'Bolinho de arroz.', 'Bolinho de arroz recheado.'],
    '3.3':['TUM!', 'Don!', 'ドン！', 'Bum!'],
    '3.4':['Ora, ora!', 'Olha só!', 'Ora essa!'],
}


def chapter():
    def slot(k):
        v = dict(zip('ABCD', VARIANTS[k]))
        if k == '3.4':
            del v['C']
            return {'question':k,'id':'habit','variants':v}
        return {'question':k,'variants':v}
    return dict(number=3, volume='02', title='O sino', title_en='O chamado',
                title_original='鐘', sources=['JP E1', 'EN E1'], credits=['Lia'],
                characters={'Mei':{'habit':'Ora essa!'}},
                blocks=[{'kind':'narration','text':slot('1.1')},
                        {'text':'Abriu a janela.', 'join':['B']},
                        {'text':'A noite caía.', 'join':['C']},
                        {'kind':'dialogue','speaker':'Mei','text':[slot('3.4'),' ',slot('1.2')]},
                        {'kind':'thought','original_wrap':'『{text}』','text':'Agora?'},
                        {'text':[slot('2.1'),' chamou ',slot('2.2'),'.']},
                        {'text':[slot('2.3'),' chegou à ',slot('2.4'),'. ',slot('1.3')]},
                        {'text':[slot('2.5'),{'note':{'source':'Nota da autora.',
                                 'existing':'Nota da edição de referência.',
                                 'essential':'É o lanche de viagem.',
                                 'detailed':'A família costuma embrulhá-lo em alga.'}}]},
                        {'kind':'sfx','text':slot('3.3')}])


def draft(options=None):
    return render(options or {}, DETAILS, chapter())


class TextChoices(unittest.TestCase):
    def test_supplied_literary_and_character_variants(self):
        for key, texts in VARIANTS.items():
            samples = []
            for letter, expected in zip('ABCD', texts):
                with self.subTest(field=key, option=letter):
                    result = draft({key:letter})
                    self.assertEqual(result['checks'], [])
                    self.assertIn(expected, result['markdown'])
                    self.assertTrue(any(d['question']==key and d['choice']==letter
                                        for d in result['selections']))
                    samples.append(result['markdown'])
            self.assertEqual(len(set(samples)), len(texts))

    def test_source_and_translator_notes(self):
        policies = {
            'A':['source','existing'], 'B':['source','existing','essential'],
            'C':['source','existing','detailed'], 'D':['source'],
        }
        proofs = set()
        for letter, expected in policies.items():
            with self.subTest(letter=letter):
                result = draft({'2.6':letter})
                self.assertEqual(result['checks'], [])
                self.assertEqual([n['kind'] for n in result['notes']], expected)
                self.assertIn('[^n1]: Nota da autora.', result['markdown'])
                self.assertEqual(result['markdown'].count('[^n'), 2*len(expected))
                proofs.add(result['markdown'])
        self.assertEqual(len(proofs), 4)

    def test_standalone_speech_and_thought(self):
        line = 'Ora, ora! Ocê ouviu?'
        for letter, expected in zip('ABCDE', ['— '+line, '“'+line+'”', '「'+line+'」',
                                              'Mei: ['+line+']', 'Mei — «'+line+'»']):
            self.assertIn(expected, draft({'3.1':letter})['markdown'])
        for letter, expected in zip('ABCD',['『Agora?』','*Agora?*','“Agora?”','_Agora?_']):
            self.assertIn(expected, draft({'3.2':letter})['markdown'])
        c = chapter()
        c['blocks'] = [{'text':'Ela perguntou “Cadê?” e saiu.'},
                       {'kind':'dialogue','text':'“Aqui”, eu disse.'}]
        result = render({'3.1':'D'}, {}, c)
        self.assertIn('perguntou “Cadê?” e saiu.', result['markdown'])
        self.assertIn('???: [“Aqui”, eu disse.]',result['markdown'])
        self.assertTrue(result['checks'])

    def test_concealed_identity_keeps_label_and_evidence_private(self):
        c = chapter()
        block = dict(kind="dialogue", text="Quem vem lá?", speaker="???",
                     speaker_status="narrative_anonymity", speaker_evidence="Voz atrás da porta, §3")
        c["blocks"] = [block]
        for option in ("D", "E"):
            proof = render({"3.1":option}, DETAILS, c)
            self.assertFalse(proof["checks"])
            self.assertIn("???", proof["markdown"])
            self.assertNotIn("porta", proof["markdown"])
        for patch in ({"speaker_evidence":" "}, {"speaker_evidence":True},
                      {"speaker_status":"pending"}, {"speaker_status":None}):
            c["blocks"] = [dict(block, **patch)]
            self.assertTrue(render({"3.1":"D"}, {}, c)["checks"])
        del block["speaker"]
        c["blocks"] = [block]
        self.assertTrue(render({"3.1":"D"}, {}, c)["checks"])

    def test_paragraphs(self):
        for letter, first, second in [('A','\n\n','\n\n'), ('B',' ','\n\n'), ('C','\n\n',' ')]:
            text = draft({'4.1':letter})['markdown']
            self.assertIn('se virou.'+first+'Abriu a janela.'+second+'A noite caía.', text)
        c = chapter()
        c['blocks'][0]['join'] = ['B']
        with self.assertRaises(ValueError):
            render({'4.1':'B'}, {}, c)

    def test_headings_and_filenames(self):
        for letter, expected in zip('ABC',['O sino','O chamado','O sino (鐘)']):
            result = draft({'4.2':letter})
            self.assertEqual(result['title'], expected)
            self.assertIn(expected,result['markdown'].splitlines()[0])
            self.assertIn(expected,result['filename'])
        for letter, heading in zip('ABCD', ['# O sino\n', '# V02 · C03 — O sino\n',
                  '# V02 · C03 — O sino\n\n**Fontes** — JP E1, EN E1\n\n**Créditos** — Lia\n',
                  '# O sino · capítulo 03\n']):
            self.assertTrue(draft({'4.3':letter})['markdown'].startswith(heading))
        for letter, filename in zip('ABCD', ['03.md','03 - O sino.md','V02-C03.md','cap-03.md']):
            self.assertEqual(draft({'4.4':letter})['filename'], filename)

    def test_metadata_and_preservation(self):
        c = chapter()
        c['title']='Uma ponte: “Leste/Oeste”?'
        c['blocks'] += [{'kind':'image','alt':'Ponte','source':'fig/01.png'},
                        {'kind':'image','text':'![Flor](fig/flor.png)'},
                        {'kind':'break'}, {'kind':'heading','text':'Retorno'},
                        {'kind':'sfx','variants':{'A':'Pá!'}}]
        original = deepcopy(c)
        proof = render({}, {}, c)
        self.assertEqual(c, original)
        self.assertEqual(proof, render({}, {}, c))
        self.assertIn(c['title'], proof['markdown'])
        self.assertNotIn('/',proof['filename'])
        self.assertIn('![Ponte](fig/01.png)\n\n![Flor](fig/flor.png)\n\n* * *\n\n## Retorno\n\nPá!',
                      proof['markdown'])

    def test_unavailable_alternatives_stay_open(self):
        c=chapter()
        for key in ('title_en','title_original','sources','credits','characters'):
            del c[key]
        c['blocks'] = [{'text':{'question':'2.3','variants':{'A':'Nome estabelecido'}}}]
        result=render({'1.1':'D','2.3':'C','3.4':'C','4.1':'C','4.2':'B','4.3':'C'}, DETAILS, c)
        for key in ['1.1D','2.3C','3.4C','4.1C','4.2B','4.3C']:
            self.assertIn(key, str(result['checks']))
        self.assertNotIn('Nome estabelecido',result['markdown'])
        self.assertIn('4.2C',str(render({'4.2':'C'}, {}, c)['checks']))

    def test_composable_and_missing_variants(self):
        c=chapter()
        c['blocks']=[{'text':{'question':'1.1','variants':{'C':['A voz de ',
            {'question':'2.3','variants':{'A':'Aki','B':'Akira'}},'.']}}},
            {'kind':'sfx','text':'Zum!'}]
        proof=render({'2.3':'B', '3.3':'C'}, {}, c)
        self.assertIn('A voz de Akira.',proof['markdown'])
        self.assertIn('3.3',str(proof['checks']))
        self.assertEqual(len(proof['selections']),2)
        self.assertNotIn('A voz de Aki.',proof['markdown'])

    def test_reject_bad_or_unsafe_input(self):
        for key, value in [('1.1','D'),('3.1','E'),('3.2','D'),('4.3','D'),('4.4','D'),
                           ('3.2','E'),('1.1',None)]:
            with self.assertRaises(ValueError):
                render({key:value},{},chapter())
        for field, choice, bad in [('3.1','E','{speaker}'), ('3.2','D','{text}{text}'),
                                    ('4.3','D','{title.__class__}'), ('4.4','D','../bad.md'),
                                    ('4.4','D','CON.md'), ('4.4','D','/tmp/book.md')]:
            with self.assertRaises(ValueError):
                render({field:choice},{field:bad},chapter())
        for image in ('../chapter.png','file:///etc/hosts','https://example.org/a.png','a/%2e%2e/b'):
            c=chapter()
            c['blocks'].append({'kind':'image','source':image})
            with self.assertRaises(ValueError):
                render({}, {}, c)


if __name__ == '__main__':
    unittest.main()
