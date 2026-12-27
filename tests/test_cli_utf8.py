"""Confere a CLI isolada com redirecionamento e uma página de códigos antiga."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "src/translation_project"
LIB = GUIDE if GUIDE.is_dir() else ROOT / "literary-translation/scripts"

# Simule os canais do Windows mesmo em máquinas que iniciam em UTF-8.
# No modo isolado, o Python ignora as variáveis de ambiente.
BOOT = """
import runpy, sys
for stream in (sys.stdin, sys.stdout, sys.stderr):
    stream.reconfigure(encoding="cp1252")
sys.argv.pop(0)
if sys.argv[0] == "translation_project":
    sys.path.insert(0, sys.argv.pop(1))
    runpy.run_module("translation_project", run_name="__main__", alter_sys=True)
else:
    runpy.run_path(sys.argv[0], run_name="__main__")
"""


class Utf8CLI(unittest.TestCase):
    def cli(self, entry, *args, data=b"", code=0):
        result = subprocess.run([sys.executable, "-IBS", "-c", BOOT, entry, *args],
                                input=data, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stderr)
        return (result.stderr if code else result.stdout).decode("utf-8")

    def test_configuration_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "obra"
            request = Path(tmp) / "request.json"
            work = "「月」 · Ação — 夜"
            request.write_text(json.dumps(dict(
                work=work, edition="1", profile="light_novel", review_profile="custom", confirm=True,
                answers=dict(source_language="ja", target_language="pt-BR",
                             delivery="text", formats=["md"]))), encoding="utf-8")
            result = self.cli(LIB / "configure.py", "--request", request, "--project", project, "--apply")
            self.assertEqual(json.loads(result)["work"], work)
            self.assertIn(work, (project / "CONFIG.md").read_text(encoding="utf-8"))
            chapter = dict(number=1, volume=1, title="月", unit="C1", approved=True,
                           reviewed=True, blocks=[dict(kind="narration", text=work)])
            request.write_text(json.dumps(dict(chapter=chapter)), encoding="utf-8")
            direct = self.cli(LIB / "novel_text.py", request)
            self.assertIn(work, json.loads(direct)["markdown"])
            request.write_text(json.dumps(chapter), encoding="utf-8")
            proof = self.cli(LIB / "novel.py", "--project", project, "--chapter", request)
            self.assertIn(work, json.loads(proof)["markdown"])

    def test_menus_and_diagnostics(self):
        self.assertIn("★", self.cli(LIB / "novel_catalog.py", "--lang", "pt"))
        if GUIDE.is_dir():
            menu = self.cli("translation_project", ROOT / "src", "novel", "--menu")
        else:
            menu = self.cli(LIB / "project.py", "novel", "--menu")
        self.assertIn("★", menu)
        rows = self.cli(LIB / "manga.py", "--menu", "--lang", "pt")
        self.assertIn("Tradução", rows)
        self.assertEqual(len(json.loads(rows)["questions"]), 60)
        error = self.cli(LIB / "manga.py", "--月", code=2)
        self.assertIn("--月", error)

    def test_flow_stdin(self):
        chapter = dict(volume=1, number=1, markdown="「月」 · Início.\n",
                       reviewed=True, approved=True, unit="C1")
        data = json.dumps(dict(chapter=chapter, choices={}), ensure_ascii=False).encode("utf-8")
        proof = self.cli(LIB / "novel_flow.py", "-", data=data)
        self.assertEqual(json.loads(proof)["markdown"], chapter["markdown"])
