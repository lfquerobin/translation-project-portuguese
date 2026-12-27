import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "src/translation_project"
CLI = [sys.executable, "-B", "-X", "utf8"]


class Localization(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def invoke(self, *cmd, fail=False):
        p = subprocess.run([*CLI, *cmd], cwd=ROOT,
                           capture_output=True, encoding="utf8")
        self.assertEqual(p.returncode == 0, not fail, p.stderr or p.stdout[:300])
        self.assertNotIn("Traceback", p.stderr)
        return None if fail else json.loads(p.stdout)

    def extract(self, source, plan, fail=False):
        return self.invoke("-m", "src.translation_project", "documento", source, fail=fail)

    def apply(self, source, plan, output, fail=False):
        self.invoke("-m", "src.translation_project", "documento", source, "--plano", plan,
                    "--saida", output, fail=fail)

    def test_delivery(self):
        for fmt in ("xlsx", "csv", "tsv", "json"):
            with self.subTest(fmt=fmt):
                self.roundtrip(fmt)

    def roundtrip(self, fmt):
        base = self.dir / fmt
        base.mkdir()
        project = base / "project"
        request = base / "setup.json"
        request.write_text(json.dumps(dict(work="Menu", edition="A", profile="document", confirm=True,
                                          answers=dict(source_language="en", target_language="pt-BR",
                                                       delivery="document", formats=[fmt]))))
        self.invoke(SCRIPTS / "configure.py", "--project", project, "--request", request, "--apply")
        saved = json.loads((project / "projeto.json").read_bytes())
        self.assertEqual(saved["convencoes"]["configuracao"]["settings"]["formats"], [fmt])
        source = base / ("en." + fmt)
        plan = base / "plan.json"
        output = base / ("pt." + fmt)
        if fmt == "xlsx":
            ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
            with ZipFile(source, "w") as book:
                book.writestr("[Content_Types].xml", "<Types/>")
                book.writestr("xl/workbook.xml", f"<workbook {ns}/>")
                book.writestr("xl/sharedStrings.xml", f'<sst {ns}><si><t>Hi {{name}}</t></si></sst>')
                book.writestr("xl/worksheets/sheet1.xml", f'<worksheet {ns}><sheetData><row>'
                              '<c r="A1" t="s"><v>0</v></c><c r="B1"><f>1+1</f><v>2</v></c>'
                              '<c r="C1" t="inlineStr"><is><t>Bye</t></is></c></row></sheetData></worksheet>')
        elif fmt == "json":
            source.write_bytes(b'{"a/b":[true,null,1.00,{"~id":"Hi {name}"}],"b":"Bye"}')
        else:
            source.write_bytes(('\ufeff001,"Hi {name}",Bye,=A1,,\r\n"two\n""lines""",,3\r\n'
                                .replace(",", "\t" if fmt == "tsv" else ",")).encode())
        original = source.read_bytes()
        data = self.extract(source, plan)
        rows = data["segments"]
        self.assertEqual(rows[0]["source"], "Hi {name}")
        if fmt == "json":
            self.assertEqual(rows[0]["location"], "/a~1b/3/~0id")
        for row in rows:
            row["target"] = row["source"]
        rows[0]["target"] = "Olá"
        plan.write_text(json.dumps(data))
        self.apply(source, plan, output, fail=True)
        self.assertFalse(output.exists())
        if fmt in ("csv", "tsv"):
            rows[0]["target"] = "=1+1 {name}"
            plan.write_text(json.dumps(data))
            self.apply(source, plan, output, fail=True)
        rows[0]["target"] = 'Olá, "{name}" & você'
        rows[1]["target"] = "Tchau"
        plan.write_text(json.dumps(data))
        self.apply(source, plan, output)
        self.assertEqual(original, source.read_bytes())
        if fmt == "xlsx":
            with ZipFile(output) as book:
                sheet = book.read("xl/worksheets/sheet1.xml")
                self.assertIn(b"<f>1+1</f><v>2</v>", sheet)
                self.assertIn(b"<is><t>Tchau</t></is>", sheet)
        elif fmt == "json":
            self.assertIn(b'"a/b":[true,null,1.00,{"~id":', output.read_bytes())
        else:
            self.assertTrue(output.read_bytes().startswith(b"\xef\xbb\xbf"))
            reader = csv.reader(io.StringIO(output.read_bytes().decode("utf-8-sig"), newline=""),
                                delimiter="," if fmt == "csv" else "\t")
            self.assertEqual(list(reader), [["001", rows[0]["target"], "Tchau", "=A1", "", ""],
                                            ['two\n"lines"', "", "3"]])
        translated = self.extract(output, base / "check.json")
        self.assertEqual([r["target"] for r in rows], [r["source"] for r in translated["segments"]])
        self.assertEqual(data["structure"], translated["structure"])
        audit = self.invoke("-m", "src.translation_project", "documento", source, "--comparar", output)
        self.assertTrue(audit["ok"])
        self.invoke(SCRIPTS / "hybrid.py", "--project", project, "--unit", "A", "--source", source,
                    "--draft", output, "--final", output)
        self.apply(source, plan, output, fail=True)
        if fmt == "json":
            output.write_bytes(output.read_bytes().replace(b'"a/b"', b'"changed"'))
            self.invoke(SCRIPTS / "hybrid.py", "--project", project, "--unit", "A", "--source", source,
                        "--draft", output, "--final", output, fail=True)

    def test_stale_plan(self):
        source = self.dir / "source.json"
        plan = self.dir / "plan.json"
        source.write_bytes(b'{"start":"Go"}')
        data = self.extract(source, plan)
        data["segments"][0]["target"] = "Ir"
        plan.write_text(json.dumps(data))
        source.write_bytes(b'{"start":"Go","limit":2}')
        self.apply(source, plan, self.dir / "target.json", fail=True)

    def test_invalid(self):
        for name, raw in [("bad.json", '{"a":"A","a":"B"}'), ("bad.csv", '"bad"x,y')]:
            path = self.dir / name
            path.write_text(raw)
            self.extract(path, self.dir / "p.json", fail=True)
