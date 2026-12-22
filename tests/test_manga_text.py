import json
from pathlib import Path
import runpy
import unittest

root = Path(__file__).resolve().parents[1]
mod = runpy.run_path(str(next(p for p in (
    root / 'src/translation_project/manga_text.py',
    root / 'literary-translation/scripts/manga_text.py',
    Path(__file__).with_name('text.py')) if p.exists())))
catalog = mod["CATALOG"]

samples = {
    "1.1": ["Já vou!", "Vou agora mesmo!", "Estou a caminho!", "Indo!", "Já estou indo!"],
    "1.2": ["Pode entrar.", "Queira entrar.", "Entra aí.", "Entre.", "Entrai."],
    "1.3": ["Ora, ora!", "Nossa!", "Ora essa!"],
    "1.4": ["O gato comeu sua língua?", "Perdeu a língua pro gato?", "Engoliu a língua?"],
    "1.5": ["Preciso sair agora mesmo.", "Tenho que ir.", "Já vou sair."],
    "2.1": ["Mei", "Mei-san", "senhora Mei"],
    "2.2": ["山田太郎", "Yamada Tarō", "Taro Yamada", "Tarô Yamada"],
    "2.3": ["火球", "Bola de Fogo", "Kakyū", "Esfera Flamejante"],
    "2.4": ["onigiri", "bolinho de arroz onigiri", "bolinho de arroz"],
    "3.2": ["Você também", "Você", "Você também vai"]
}
details = {"4.1":"DejaVu Sans","4.2":{"Mei":"DejaVu Serif"},"4.3":{"shout":"DejaVu Serif"},
           "4.5":{"min":14,"size":24},"4.6":{"padding":.08,"leading":1.2}}


def segment(key):
    return {"question":key, "variants":dict(zip("ABCDE",samples[key])), "approved":True}


def run(key, letter, regions, options=details, **extra):
    values = {k:v[3][0][0] for k,v in catalog.items()}
    values[key] = catalog[key][3][ord(letter)-65][0]
    book = dict(pages=[dict(regions=regions)],**extra)
    report = {k:[] for k in ("blockers","warnings","tasks","review","changes")}
    mod["apply"](book, values, options, report)
    return book, report


def observe(key,letter):
    if key in samples:
        regions = [{"segments":[segment(key)]}]
    elif key == "2.5":
        regions = [{"text":"Mei", "translatorNote":{"text":"Tratamento", "existing":x}} for x in (True,False)]
    elif key == "3.5":
        regions = [{"text":"Tenha muito cuidado!", "overflow":True,
                    "compact":{"approved":True, "from":"Tenha muito cuidado!", "text":"Cuidado!"}}]
    else:
        regions = [{"text":"Vamos?", "angle":18, "speaker":"Mei"},
                   {"text":"Acho que sim.", "role":"thought"},
                   {"text":"Espere!", "role":"shout", "font":"Impact"}]
    book, report = run(key,letter,regions,font="Arial",fonts={"shout":"Verdana"},
        typography={"manifest":[{"family":"DejaVu Sans","license":"DejaVu"}],
                    "speakers":{"Mei":{"approved":True,"roles":{"dialogue":{"font":"Tahoma"}}}}})
    return {"regions":[{k:v for k,v in r.items() if k not in ("segments","translatorNote","compact")} for r in regions],
            "roles":book["typography"].get("roles"),"notes":report.get("notes"),
            "blocked":report["blockers"],"review":report["review"]}


class TextTest(unittest.TestCase):
    def test_options(self):
        self.assertEqual(len(catalog),21)
        for key, entry in catalog.items():
            with self.subTest(key=key):
                seen = {json.dumps(observe(key,chr(65+i)),sort_keys=True) for i in range(len(entry[3]))}
                self.assertEqual(len(seen),len(entry[3]))

    def test_approval(self):
        for key,letter in [("1.3","C"), ("1.5","C"), ("2.2","C"), ("2.3","B"), ("3.2","C")]:
            slot = segment(key)
            slot["approved"] = False
            self.assertTrue(run(key,letter,[{"segments":[slot]}])[1]["blockers"])
        slot = segment("1.1")
        del slot["variants"]["B"]
        self.assertTrue(run("1.1","B",[{"segments":[slot]}])[1]["blockers"])
        self.assertTrue(run("3.5","B",[{"text":"Outra frase","overflow":True,
                         "compact":{"approved":True,"from":"Frase","text":"Outra"}}])[1]["blockers"])

    def test_no_silent_changes(self):
        frozen = [{"text":"Oi","unchanged":True},{"text":"Tam","effect":True},{"text":"Bar","role":"sign"}]
        before = json.dumps(frozen)
        run("4.4","B",frozen)
        self.assertEqual(before,json.dumps(frozen))
        self.assertTrue(run("4.4","B",[{"text":"Oi","locked":True}])[1]["blockers"])
        r = {"text":"Oi","lines":["Oi"],"segments":["Olá, ",segment("2.1"),"!"]}
        run("2.1","B",[r])
        self.assertEqual(r["text"],"Olá, Mei-san!")
        self.assertNotIn("lines",r)

    def test_scope(self):
        r = {"text":"Oi","speaker":"Yuri"}
        self.assertFalse(run("4.2","C",[r])[1]["changes"])
        self.assertNotIn("font",r)
        self.assertTrue(run("2.1","B",[r])[1]["tasks"])
        r = {"segments":["Mei",{"question":"2.1","variants":{"A":""}}]}
        run("2.1","A",[r])
        self.assertEqual(r["text"],"Mei")
        regions = [{"text":"A","role":"thought"},{"text":"B","role":"thought","approved":True}]
        self.assertIn("p1.r2", run("3.3","B",regions)[1]["blockers"][0])

    def test_validation(self):
        for key,letter,value in [("4.1","B",'A"B'),("4.2","C",{}),("4.3","C",{"fake":"Arial"}),
                                ("4.5","C",{"min":20,"size":12}),("4.6","D",{"padding":.6,"leading":1})]:
            with self.assertRaises(ValueError):
                run(key,letter,[],{key:value})
        self.assertTrue(run("4.1","B",[])[1]["blockers"])
        entry = dict(family="DejaVu Sans", license="DejaVu", file="font.ttf",sha256="a"*64)
        self.assertFalse(run("4.1","C",[],typography={"manifest":[entry]})[1]["blockers"])


if __name__ == "__main__":
    unittest.main()
