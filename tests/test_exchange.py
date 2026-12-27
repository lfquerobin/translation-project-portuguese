"""End-to-end bilingual exchange, using only isolated temporary projects."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "src/translation_project"
COMMAND = ["-m", "src.translation_project", "intercambio"]
X1 = """<xliff version="1.2" xmlns="urn:oasis:names:tc:xliff:document:1.2">
<file original="game" datatype="plaintext" source-language="en"><body>
<trans-unit id="1"><source>Hi <g id="1">friend</g>!</source><note>Hint</note></trans-unit>
<trans-unit id="2" approved="yes"><source>Play</source><target>Jogar</target></trans-unit>
<group id="g" translate="no"><trans-unit id="3"><source>UI</source></trans-unit></group>
</body></file></xliff>"""
X2 = """<xliff version="2.0" xmlns="urn:oasis:names:tc:xliff:document:2.0" srcLang="en">
<file id="f"><unit id="u"><segment state="initial"><source>Save {n}</source></segment>
<segment state="final"><source>Exit</source><target>Sair</target></segment></unit></file></xliff>"""
POT = r'''msgid ""
msgstr ""
"Content-Type: text/plain; charset=CHARSET\n"
"Plural-Forms: nplurals=INTEGER; plural=EXPRESSION;\n"

#: menu:3
#, c-format
msgctxt "inventory"
msgid "%d apple"
msgid_plural "%d apples"
msgstr[0] ""
msgstr[1] ""

msgctxt "noun"
msgid "Sa"
"ve"
msgstr ""

msgctxt "verb"
msgid "Save"
msgstr ""
'''


class Exchange(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name)
        self.project = self.base / "project"
        req = self.base / "request.json"
        req.write_text(json.dumps(dict(work="Menu", edition="1", profile="document", confirm=True,
                                       answers=dict(source_language="en", target_language="pt-BR",
                                                    delivery="document", formats=["xlf", "xliff", "po", "tmx", "tbx"]))))
        self.call(SCRIPTS / "configure.py", "--project", self.project, "--request", req, "--apply")
        self.cfg = (self.project / "projeto.json").read_bytes()
        self.args = ["--project", self.project, "--unit", "A"]

    def call(self, *args, fail=False):
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=ROOT,
                           capture_output=True, encoding="utf8")
        self.assertNotIn("Traceback", p.stderr)
        self.assertEqual(p.returncode == 0, not fail, p.stderr or p.stdout)
        if not fail:
            return json.loads(p.stdout)

    def plan(self, fmt, text, fail=False):
        self.src = self.base / ("source." + fmt)
        self.src.write_bytes(text.encode())
        self.file = self.base / (fmt + ".json")
        self.target = self.base / ("result." + ("po" if fmt == "pot" else fmt))
        self.call(*COMMAND, self.src, self.file, *self.args, fail=fail)
        if not fail:
            self.data = json.loads(self.file.read_bytes())
            return self.data["segments"]

    def apply(self, fail=False, other=None):
        self.file.write_text(json.dumps(self.data))
        out = other or self.target
        self.call(*COMMAND, self.src, out, *self.args, "--apply", self.file, fail=fail)
        self.assertEqual((self.project / "projeto.json").read_bytes(), self.cfg)
        if fail:
            self.assertFalse(out.exists())
        elif not other:
            self.call(*COMMAND, self.src, out, *self.args, "--compare")
            self.call(SCRIPTS / "hybrid.py", *self.args, "--source", self.src,
                      "--draft", out, "--final", out)

    def test_xliff(self):
        rows = self.plan("xlf", X1)
        self.assertEqual([r["locked"] for r in rows], [False, True, True])
        rows[0]["target"] = "Oi, amigo!"
        self.apply(True)
        rows[0]["target"] = "Oi, ⟦1⟧amigo⟦2⟧!"
        rows[1]["target"] = "Jogar agora"
        self.apply(True)
        rows[1]["target"] = "Jogar"
        self.apply()
        self.assertIn('<target>Oi, <g id="1">amigo</g>!</target>', self.target.read_text("utf8"))
        self.target.write_bytes(self.target.read_bytes().replace(b"Hint", b"Changed"))
        self.call(*COMMAND, self.src, self.target, *self.args, "--compare", fail=True)
        rows = self.plan("xliff", X2)
        rows[0]["target"] = "Salvar"
        self.apply(True)
        rows[0]["target"] = "Salvar {n}"
        self.apply()
        self.assertIn(b'state="translated"', self.target.read_bytes())

    def test_gettext(self):
        rows = self.plan("pot", POT)
        self.assertEqual(len(rows), 4)
        for r, value in zip(rows, ("%d maçã", "%d maçãs", "Salvamento", "Salvar")):
            r["target"] = value
        self.apply()
        translated = self.target.read_text("utf8")
        self.assertIn("Language: pt_BR", translated)
        self.assertIn("#: menu:3", translated)
        rows = self.plan("po", translated.replace('msgstr "Salvar"', 'msgstr ""'))
        self.target = self.base / "second.po"
        self.assertTrue(rows[0]["locked"])
        rows[-1]["target"] = "Gravar"
        self.apply()

    def test_fuzzy(self):
        text = POT.replace("charset=CHARSET", "charset=UTF-8").replace("INTEGER", "2")
        text = text.replace("EXPRESSION", "(n > 1)").replace("#, c-format", "#, fuzzy, c-format")
        rows = self.plan("po", text)
        for row in rows:
            row["target"] = row["source"]
        self.apply(True)
        for row in rows[:2]:
            row["approved"] = True
        self.apply()
        self.assertNotIn(b"fuzzy", self.target.read_bytes())
        self.assertIn(b"#, c-format", self.target.read_bytes())

    def test_memory_and_terms(self):
        for fmt in ("tmx", "tbx"):
            rows = self.plan(fmt, self.make(fmt))
            self.apply(True)
            rows[0].update(approved=True, target="Gravar {n}")
            self.apply(True)
            rows[1]["approved"] = True
            self.apply()
            self.assertIn(b"Gravar", self.target.read_bytes())

    def make(self, fmt):
        if not hasattr(self, "seed"):
            self.seed = self.plan("xliff", X2)
            self.seed[0]["target"] = "Salvar {n}"
            self.original = self.src, self.file, self.data
        self.src, self.file, self.data = self.original
        dest = self.base / ("new." + fmt)
        self.seed[0]["approved"] = False
        self.apply(True, dest)
        for r in self.seed:
            r["approved"] = True
        self.apply(other=dest)
        ET.parse(dest)
        return dest.read_text("utf8")

    def test_reference(self):
        self.make("tmx")
        self.src = self.base / "fresh.xlf"
        self.src.write_bytes(X2.encode())
        self.file = self.base / "new-plan.json"
        self.target = self.base / "reviewed.xlf"
        self.args.extend(["--reference", self.base / "new.tmx"])
        self.call(*COMMAND, self.src, self.file, *self.args)
        self.data = json.loads(self.file.read_bytes())
        row = self.data["segments"][0]
        self.assertEqual((row["suggestion"], row["target"]), ("Salvar {n}", ""))
        row["target"] = "Gravar {n}"
        self.apply(True)
        row["approved"] = True
        self.file.write_text(json.dumps(self.data))
        self.call(*COMMAND, self.src, self.target, "--apply", self.file, *self.args)
        self.assertIn(b"Gravar", self.target.read_bytes())

    def test_tbx_legacy(self):
        text = """<martif type="TBX" xml:lang="en"><martifHeader/><text><body>
        <termEntry id="c"><langSet xml:lang="en"><tig><term>File</term></tig></langSet>
        <langSet xml:lang="pt-BR"><tig><term>Arquivo</term></tig></langSet>
        <langSet xml:lang="fr"><tig><term>Fichier</term></tig></langSet>
        </termEntry></body></text></martif>"""
        row = self.plan("tbx", text)[0]
        row.update(approved=True, target="Documento")
        self.apply()
        self.assertIn(b"Fichier", self.target.read_bytes())

    def test_tamper_and_missing_entry(self):
        rows = self.plan("xliff", X2)
        rows[0]["target"] = "Salvar {n}"
        rows[1]["locked"] = False
        self.apply(True)
        rows.pop()
        self.apply(True)

    def test_conflicts_and_language(self):
        rows = self.plan("xlf", X1.replace('Hi <g id="1">friend</g>!', 'Play'))
        rows[0]["target"] = "Brincar"
        self.apply(True)
        self.plan("xliff", X2.replace('srcLang="en"', 'srcLang="ja"'), fail=True)
        self.plan("po", POT.replace('msgstr[1] ""', ''), fail=True)
