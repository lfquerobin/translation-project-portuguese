"""Integration checks for the setup CLI, persisted views and rollback."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'src/translation_project' / 'configure.py'
REQUEST = dict(work="A ponte", edition="E1", profile="manga", confirm=True,
               answers=dict(source_language="ja", target_language="pt-BR",
                            delivery="localized", formats=["cbz"], sfx="replace"))


class SetupCLI(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dir = Path(directory.name)
        self.root = self.dir / "My work"
        self.path = self.root / "projeto.json"
        self.md = self.root / "CONFIG.md"

    def cli(self, request=None, *options, error=False):
        cmd = [sys.executable, "-I", "-B", "-S", str(SCRIPT), "--project",str(self.root),*options]
        if request is not None:
            file = self.dir / 'request.json'
            file.write_text(json.dumps(request),encoding="utf-8")
            cmd.extend(["--request",str(file)])
        p = subprocess.run(cmd,capture_output=True,encoding="utf-8")
        if error:
            self.assertNotEqual(p.returncode,0,p.stdout)
            return
        self.assertEqual(p.returncode,0,p.stderr)
        return json.loads(p.stdout)

    def register(self):
        return json.loads(self.path.read_bytes())

    def test_preview_and_confirmation(self):
        self.assertFalse(self.cli(REQUEST)['applied'])
        self.cli(dict(REQUEST,confirm=False),"--apply",error=True)
        self.cli({"confirm":True},"--apply",error=True)
        self.assertFalse(self.root.exists())
        result=self.cli(REQUEST,"--apply")
        self.assertTrue(result['applied'])
        self.assertEqual(self.cli()["questions"],[])
        self.assertEqual(self.register()['convencoes']['entrega'],dict(mode="localized",method="local",formats=["cbz"]))
        self.assertIn("A ponte",self.md.read_text(encoding="utf-8"))

    def test_draft_and_recovery(self):
        self.cli(dict(REQUEST,answers={"source_language":"ja"}),"--save-draft")
        self.assertFalse(self.path.exists())
        self.assertIn("delivery",self.cli(None,"--resume")['pending'])
        self.cli({"confirm":True,"answers":dict(target_language="pt-BR",delivery="localized",formats=["png"])},
                 "--resume","--apply")
        self.assertFalse((self.root/".config-draft.json").exists())
        self.assertEqual(self.cli()['settings']['formats'],["png"])

    def test_stale(self):
        self.cli(REQUEST,"--apply")
        old=self.cli()['base']
        self.cli({"answers":{"reports":"none"}},"--save-draft")
        self.path.write_bytes(self.path.read_bytes()+b" ")
        self.cli({"confirm":True},"--resume","--apply",error=True)
        self.cli(dict(REQUEST,base=old),"--apply",error=True)

    def test_scope_and_rollback(self):
        self.cli(REQUEST,"--apply")
        local={"scope":"page","unit":"C03/P5"}
        self.cli(dict(local,answers={"formats":["png"]},confirm=True),"--apply")
        self.assertEqual(self.cli(local)["settings"]["formats"],["png"])
        self.assertEqual(self.cli()["settings"]["formats"],["cbz"])
        self.cli({"answers":{"style":"faithful"},"confirm":True},"--apply")
        self.assertEqual(self.cli()["settings"]["style"],"faithful")
        self.assertIn("style",self.cli(None,"--rollback","1")["impact"]["editorial"])
        self.cli(None,"--rollback","1","--apply")
        self.assertEqual(self.cli(local)["settings"]["formats"],["cbz"])
        self.assertEqual(len(self.register()['convencoes']['configuracao']['history']),4)
        self.cli(None,"--rollback","30","--apply",error=True)

    def test_manual_preserves_notes(self):
        self.cli(REQUEST,"--manual","--apply")
        self.assertFalse(self.path.exists())
        self.md.write_bytes(b"Personal notes\n"+self.md.read_bytes())
        self.cli({"confirm":True,"answers":{"reports":"none"}},"--manual","--apply")
        self.assertTrue(self.md.read_bytes().startswith(b"Personal notes"))
        self.assertEqual(self.cli(None,"--manual")['settings']['reports'],'none')
        self.cli(REQUEST,"--apply",error=True)

    def test_legacy(self):
        self.root.mkdir()
        old=dict(schema=2,obra="A ponte",versao="E1",idioma_destino="pt-BR",
                 unidades=[dict(id="C12",archive="unchanged")],custom={"voice":3},
                 convencoes={"local":True,"entrega":{"mode":"localized","formats":["cbz"]}})
        self.path.write_text(json.dumps(old),encoding="utf-8")
        self.cli({"profile":"manga","source_language":"ja","confirm":True},"--apply")
        for k in ("custom","unidades"):
            self.assertEqual(self.register()[k],old[k])
        self.assertEqual(self.cli({"answers":{"reports":"none"}})["affected"],[])
        self.assertEqual(self.cli({"answers":{"sfx":"inline"}})["affected"],["C12"])
        self.cli({"answers":{"target_language":"fr"},"confirm":True},"--apply",error=True)

    def test_other_registers(self):
        self.root.mkdir()
        self.path.write_bytes(b'{"schema":1}')
        self.cli(REQUEST,"--apply",error=True)
        self.assertEqual(self.path.read_bytes(),b'{"schema":1}')
        self.path.unlink()
        self.md.write_bytes(b"local configuration")
        self.cli(REQUEST,"--manual","--apply",error=True)
        self.assertEqual(self.md.read_bytes(),b"local configuration")

    def test_adapter_does_not_migrate(self):
        self.root.mkdir()
        raw=b'{"schema":1,"obra":"Book","versao":"E1","idioma":"pt-BR","custom":true}'
        self.path.write_bytes(raw)
        request=dict(REQUEST,work="Book")
        self.cli(request,"--apply",error=True)
        self.cli(request,"--manual","--apply")
        self.assertEqual(self.path.read_bytes(),raw)
        self.assertEqual(self.cli(None,"--manual")["settings"]["formats"],["cbz"])

    def test_sheet(self):
        source=self.dir/"original.json"
        target=self.dir/"new.json"
        source.write_bytes(b'{"pages":[{"image":"page.png"}]}')
        options=("--apply","--sheet",str(source),"--output",str(target))
        self.cli(REQUEST,*options)
        sheet=json.loads(target.read_bytes())
        self.assertTrue(sheet["inArt"])
        self.assertEqual(sheet["delivery"]["formats"],["cbz"])
        self.assertEqual(sheet["pages"],json.loads(source.read_bytes())["pages"])
        previous=self.path.read_bytes()
        self.cli(REQUEST,*options,error=True)
        self.assertEqual(self.path.read_bytes(),previous)

    def test_protected_derived_view(self):
        self.cli(REQUEST,"--apply")
        self.md.write_bytes(self.md.read_bytes().replace(b'"cbz"',b'"png"'))
        self.cli(REQUEST,"--apply",error=True)

    def test_entrypoint(self):
        if SCRIPT.parent.name=="scripts":
            cmd=[str(SCRIPT.parent/"project.py"),"configure"]
        else:
            cmd=["-m","src.translation_project","configurar"]
        p=subprocess.run([sys.executable,"-B",*cmd,"--project",str(self.root)],cwd=ROOT,capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn("kind",json.loads(p.stdout)["pending"])


if __name__=="__main__":
    unittest.main()
