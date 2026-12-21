import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
COMMAND = [sys.executable, "-B", "-X", "utf8", "-m", "src.translation_project", "documento"]


class Audit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def call(self, *args, status=0):
        p = subprocess.run([*COMMAND, *args], cwd=ROOT, capture_output=True)
        self.assertEqual(status, p.returncode, p.stderr)
        if status != 2:
            return json.loads(p.stdout)

    def test_markdown(self):
        a, b = self.root / "a.md", self.root / "b.md"
        a.write_text("![Lua](img.png)", "utf8")
        b.write_text("![Lune](img.png)", "utf8")
        report = self.call(a, "--comparar", b)
        self.assertTrue(report["ok"])
        self.assertTrue(report["source"]["links"])
        b.write_text("Lune", "utf8")
        self.assertTrue(self.call(a, "--comparar", b, status=1)["errors"])

    def test_unicode(self):
        a = self.root / "a.html"
        a.write_text('<p hidden>\u200fسلام 123\ufffd</p>', "utf8")
        info = self.call(a, "--auditar")["source"]
        for key in ("hidden", "unicode", "mixed", "bidi"):
            self.assertTrue(info[key])

    def test_conversion(self):
        a, b = self.root / "a.xhtml", self.root / "b.xhtml"
        a.write_bytes('<?xml version="1.0" encoding="Shift_JIS"?><p>月</p>'.encode("shift_jis"))
        args = (a, "--codificacao", "shift_jis", "--copia-utf8", b)
        self.call(*args)
        self.assertIn('encoding="UTF-8"?><p>月', b.read_text("utf8"))
        self.call(*args, status=2)

    def test_assets(self):
        a, b = self.root / "a.odt", self.root / "b.odt"
        for path in (a, b):
            with ZipFile(path, "w") as z:
                z.writestr("content.xml", '<t:p xmlns:t="urn:oasis:names:tc:opendocument:xmlns:text:1.0">月</t:p>')
                z.writestr("img.png", path.name)
        result = self.call(a, "--comparar", b, status=1)
        self.assertNotEqual(result["source"]["resources"], result["copy"]["resources"])
