import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "src/translation_project/configure.py"


class ProjectName(unittest.TestCase):
    def invoke(self, *args, fail=False):
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", SCRIPT, *args],
                           capture_output=True, encoding="utf8")
        self.assertEqual(p.returncode == 0, not fail, p.stderr or p.stdout)
        self.assertNotIn("Traceback", p.stderr)
        if not fail:
            return json.loads(p.stdout)

    def test_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            req = parent / "setup.json"
            for work, profile, name in [
                    ("Tokyo Revengers", "anime", "tokyo-revengers-anime"),
                    ("Re:Zero", "light_novel", "re-zero-light-novel"),
                    ("Ação & Água — II", "web-novel", "acao-agua-ii-web-novel"),
                    ("風の谷", "document", "風の谷-document")]:
                with self.subTest(work=work):
                    item = dict(work=work, profile=profile, edition="E1", confirm=True,
                                answers=dict(delivery="document", source_language="ja", target_language="pt-BR",
                                             formats=["srt" if profile == "anime" else "txt"]))
                    req.write_text(json.dumps(item))
                    args = ["--parent", parent, "--request", req]
                    self.assertEqual(self.invoke(*args)["project_name"], name)
                    folder = parent / name
                    self.assertFalse(folder.exists())
                    self.invoke(*args, "--apply")
                    data = json.loads((folder / "projeto.json").read_bytes())
                    self.assertEqual((data["obra"], data["nome_projeto"]), (work, name))
                    self.assertEqual(self.invoke("--project", folder)["project_name"], name)
                    self.invoke(*args, "--apply", fail=True)
            req.write_text(json.dumps(dict(work="../", profile="anime")))
            self.invoke("--parent", parent, "--request", req, fail=True)
