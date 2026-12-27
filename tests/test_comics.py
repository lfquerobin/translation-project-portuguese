"""Synthetic, local visual pipeline fixtures. No RAR writer or proprietary artwork needed."""
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT/"src/translation_project"
TOOLS = ROOT/"tools"
CLI = ["-m","src.translation_project","quadrinhos"]
SVG = '''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="288">
<rect width="440" height="288" fill="#122638"/>
<rect x="8" y="8" width="424" height="272" rx="6" fill="#ffce91"/>
<circle cx="337" cy="156" r="42" fill="#f57251"/>
<path d="M8 184 L120 160 L200 194 L432 180 V280 H8 Z" fill="#448aa1"/>
<path d="M78 210 H254 L224 235 H104 Z M165 140 V203 H95 Z" fill="#122638"/>
<path d="M174 139 V203 H232 Z" fill="white"/>
<rect x="42" y="25" width="356" height="96" rx="46" fill="white" stroke="#122638" stroke-width="3"/>
<text x="220" y="83" font-family="Arial" font-size="26" text-anchor="middle">ALL ABOARD!</text>
</svg>'''


def archive(entries):
    def block(kind, flags, body):
        data = struct.pack("<BHH", kind, flags, len(body)+7)+body
        return struct.pack("<H", zlib.crc32(data) & 65535)+data
    result = b"Rar!\x1a\x07\x00"+block(0x73, 0, bytes(6))
    for label, data in entries:
        name = label.encode()
        info = struct.pack("<IIBIIBBHI", len(data), len(data), 2, zlib.crc32(data),
                           0, 20, 48, len(name), 32)
        result += block(0x74, 0x8000, info+name)+data
    return result+block(0x7b, 0, b"")


class Comics(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def call(self, *args, fail=False):
        cmd = list(args) if args[0]=="node" else [sys.executable, "-B", "-X", "utf8", *args]
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, encoding="utf8")
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(proc.returncode==0, not fail, proc.stderr or proc.stdout)
        if not fail and proc.stdout.strip().startswith("{"):
            return json.loads(proc.stdout)

    def setup_project(self, formats, **extra):
        req = self.root/"request.json"
        req.write_text(json.dumps(dict(work="Paper Harbor", edition="A", profile="manga", confirm=True,
                answers=dict(delivery="localized", formats=formats, source_language="en",
                             target_language="pt-BR", **extra))))
        args = [SCRIPTS/"configure.py", "--parent", self.root, "--request", req]
        project = self.root/"paper-harbor-manga"
        self.call(*args)
        self.assertFalse(project.exists())
        self.call(*args, "--apply", fail=bool(extra))
        return project

    def test_configuration(self):
        project = self.setup_project(["psd","svg","ora"])
        src = self.root/"sheet.json"
        src.write_bytes(b'{"pages":[{"image":"01.png"}]}')
        out = self.root/"projected.json"
        self.call(SCRIPTS/"configure.py", "--project", project, "--sheet", src, "--output", out, "--apply")
        projected = json.loads(out.read_bytes())
        self.assertTrue(projected["layers"])
        self.assertEqual(projected["delivery"]["formats"], ["psd","svg","ora"])

    def test_flat_conflict(self):
        self.assertFalse(self.setup_project(["psd"], layers="flat").exists())

    def test_invalid_inputs(self):
        for ext, data in [("ora",b"no"), ("cbr",b"bad"), ("svg",SVG.replace("<circle", "<script").encode()),
                          ("svg",SVG.replace("<rect ", '<rect onclick="do()" ').encode()),
                          ("svg",SVG.replace("<circle", '<image href="https://example.org/a.png"').encode())]:
            src = self.root/("bad."+ext)
            src.write_bytes(data)
            self.call(*CLI,src,self.root/"bad",fail=True)
            self.assertFalse((self.root/"bad").exists())

    @unittest.skipUnless(os.environ.get("COMICS_E2E")=="1","requires Node graphics dependencies and libarchive")
    def test_full(self):
        self.demo(self.root)

    def demo(self, root):
        self.root=root
        src=root/"original.svg"
        src.write_bytes(SVG.encode())
        self.call(*CLI,src,root/"art")
        source=(root/"art/0001.png").read_bytes()
        cbr=root/"original.cbr"
        cbr.write_bytes(archive([("../cover.png",source)]))
        self.call(*CLI,cbr,root/"unsafe",fail=True)
        self.assertFalse((root/"cover.png").exists())
        cbr.write_bytes(archive([("10.png",source),("2.png",source)]))
        pages=root/"pages"
        self.assertEqual(self.call(*CLI,cbr,pages)["pages"],2)
        self.call(*CLI,cbr,pages,fail=True)
        book=json.loads((pages/"book.json").read_bytes())
        self.assertEqual([p["original"] for p in book["pages"]],["2.png","10.png"])
        book.update(size=26,min=18,profile="comic")
        for p in book["pages"]:
            p["regions"]=[dict(source="ALL ABOARD!",text="TODOS A BORDO!",speaker="Mira",
                               box=[72,42,296,62],masks=[[90,48,260,50]])]
        sheet=pages/"sheet.json"
        sheet.write_text(json.dumps(book))
        formats=["psd","ora","svg","cbz","png"]
        project=self.setup_project(formats)
        ready=pages/"configured.json"
        self.call(SCRIPTS/"configure.py","--project",project,"--sheet",sheet,"--output",ready,"--apply")
        out=root/"proof"
        self.call("node",TOOLS/"manga.mjs","build",ready,out)
        review=root/"review.json"
        cmd=["node",TOOLS/"delivery.mjs"]
        self.call(*cmd,"prepare",ready,out,review)
        self.call(*cmd,"verify",ready,out,review,fail=True)
        data=json.loads(review.read_bytes())
        self.assertEqual(len(data["artifacts"]),9)
        self.assertFalse(data["alerts"])
        with zipfile.ZipFile(out/"localized.cbz") as z:
            for pid in ["0001","0002"]:
                self.assertEqual(z.read(pid+".png"),(out/(pid+".png")).read_bytes())
        for ext in ["psd","ora","svg"]:
            artifact=out/("0001.layers."+ext)
            self.call(*CLI,artifact,root/("read-"+ext))
            self.call("node","-e", """const {loadImage,createCanvas}=require('@napi-rs/canvas');
              const c=createCanvas(440,288).getContext('2d');
              loadImage(process.argv[1]).then(img=>{
                c.drawImage(img,0,0);
                if(c.getImageData(20,20,1,1).data.join()!= '255,206,145,255') process.exit(1);
                if(!c.getImageData(70,42,300,60).data.some(x=>x<100)) process.exit(1);
              });""",root/("read-"+ext)/"0001.png")
            raw=artifact.read_bytes()
            artifact.write_bytes(raw+b"!")
            self.call(*cmd,"prepare",ready,out,root/"changed.json",fail=True)
            artifact.write_bytes(raw)
        with zipfile.ZipFile(out/"0001.layers.ora") as z:
            self.assertEqual(z.read("mergedimage.png"),(out/"0001.png").read_bytes())
            self.assertGreaterEqual(len(list(ET.fromstring(z.read("stack.xml")).iter("layer"))),5)
        self.assertIn("TODOS A BORDO!", " ".join(ET.parse(out/"0001.layers.svg").getroot().itertext()))
        self.assertEqual(src.read_bytes(),SVG.encode())
        self.assertEqual((pages/"0001.png").read_bytes(),source)
        if root.name in ("skill","guide"):
            return
        # Simulated approval for the automated fixture only.
        approve(data, "Automated test fixture only")
        review.write_text(json.dumps(data))
        self.assertEqual(self.call(*cmd,"verify",ready,out,review)["status"],"verified")


def approve(data,evidence):
    data.update(visualReview=True,finalReview=True,evidence=evidence)
    for item in data["styleReview"]:
        item.update(approved=True,context="Mira calls passengers to board.",
                    assessment="Uppercase call centered in the white balloon.")
