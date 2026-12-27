"""Configuration, screen formats and verified delivery from original scenes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "src/translation_project"
CLI = ["-m", "src.translation_project", "roteiro"]

TT = '''<tt xmlns="http://www.w3.org/ns/ttml" xmlns:ttp="http://www.w3.org/ns/ttml#parameter" xml:lang="en" ttp:frameRate="25">
<head><styling><style xml:id="s1"/></styling></head>
<body><div><p xml:id="a" begin="00:00:01:10" end="4s"><span style="s1">Hi, Mira!</span><br/>Sun &amp; sea</p>
<p begin="125f" dur="2000ms">Go!</p></div></body></tt>'''
SSA = r"""[Script Info]
ScriptType: v4.00
[V4 Styles]
Format: Name, Fontname, Fontsize, Alignment
Style: Default,Arial,24,10
[Events]
Format: Marked, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Comment: Marked=0,0:00:00.00,0:00:01.00,Default,,0,0,0,,Keep
Dialogue: Marked=0,0:00:01.00,0:00:04.00,Default,Mira,0,0,0,,{\i1}Hi, Mira!{\i0}\NGo!
"""
FDX = """<FinalDraft DocumentType="Script"><Content>
<Paragraph Type="Scene Heading" Number="1"><Text>EXT. Pier</Text></Paragraph>
<Paragraph Type="Action"><Text Style="Italic">Sun &amp; sea</Text></Paragraph>
<Paragraph Type="Character"><Text>MIRA</Text></Paragraph>
<Paragraph Type="Parenthetical"><Text>(softly)</Text></Paragraph>
<Paragraph Type="Dialogue"><Text>Go!</Text></Paragraph>
</Content><TitlePage><Content><Paragraph Type="Action"><Text>Keep</Text></Paragraph></Content></TitlePage></FinalDraft>"""
FOUNTAIN = """Title: Paper Harbor
Author: Mira

EXT. Pier #1#

!Sun & sea

MIRA
(softly)
*Go!*

[[Keep]]
"""
SCENES = dict(ttml=TT, imsc=TT.replace("<tt ", '<tt ttp:contentProfiles="http://www.w3.org/ns/ttml/profile/imsc1.1/text" '),
              dfxp=TT.replace(' xml:lang="en"', ''), ssa=SSA, fdx=FDX, fountain=FOUNTAIN)


def translate(text):
    return text.replace("Hi,", "Oi,").replace("Go!", "Vá!").replace("Sun", "Sol").replace(
        "sea", "mar").replace("Pier", "Cais").replace("softly", "baixinho")


class ScreenTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)

    def call(self, *args, fail=False):
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=ROOT,
                                capture_output=True, encoding="utf8")
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode == 0, not fail, result.stderr or result.stdout)
        if not fail:
            return json.loads(result.stdout)

    def setup_project(self, profile, fmt, fail=False):
        req = self.base / "request.json"
        req.write_text(json.dumps(dict(work="Paper Harbor", edition="A", profile=profile, confirm=True,
                                  answers=dict(delivery="document", formats=fmt,
                                               source_language="en", target_language="pt-BR"))))
        self.call(SCRIPTS / "configure.py", "--request", req, "--parent", self.base)
        result = self.call(SCRIPTS / "configure.py", "--request", req, "--parent", self.base, "--apply", fail=fail)
        if not fail:
            project = self.base / ("paper-harbor-" + profile)
            self.assertEqual(Path(result["directory"]), project.resolve())
            self.args = ["--project", project, "--unit", "Pier"]

    def pair(self, fmt, text):
        self.source = self.base / ("original." + fmt)
        self.source.write_bytes(('\ufeff' + text.replace("\n", "\r\n")).encode())
        self.target = self.base / ("pt." + fmt)
        self.plan = self.base / (fmt + "-plan.json")
        self.call(*CLI, self.source, self.plan, *self.args)
        self.data = json.loads(self.plan.read_bytes())
        for row in self.data["segments"]:
            row["target"] = translate(row["source"])
        return self.data["segments"]

    def apply(self, fail=False):
        self.plan.write_text(json.dumps(self.data))
        self.call(*CLI, self.source, self.target, *self.args, "--apply", self.plan, fail=fail)
        if fail:
            self.assertFalse(self.target.exists())


    def test_delivery(self):
        self.setup_project("anime", ["ttml", "imsc", "dfxp", "ssa"])
        for fmt, text in SCENES.items():
            if fmt == "fdx":
                self.setup_project("screenplay", ["fdx", "fountain"])
            with self.subTest(fmt=fmt):
                rows = self.pair(fmt, text)
                options = []
                if fmt in ("fdx", "fountain"):
                    self.assertEqual(rows[-1]["speaker"], "MIRA")
                    self.assertEqual([r["role"] for r in rows], ["Scene Heading", "Action", "Parenthetical", "Dialogue"])
                else:
                    options = ["--profile", "anime"]
                    self.assertEqual(rows[0]["times_ms"], [1000 if fmt == "ssa" else 1400, 4000])
                original = self.source.read_bytes()
                self.apply()
                self.assertEqual(original, self.source.read_bytes())
                expected = translate(original.decode()).replace('xml:lang="en"', 'xml:lang="pt-BR"')
                if fmt == "dfxp":
                    expected = expected.replace('Rate="25">', 'Rate="25" xml:lang="pt-BR">')
                self.assertEqual(self.target.read_bytes(), expected.encode())
                self.call(*CLI, self.source, self.target, *self.args, "--compare")
                self.call(SCRIPTS / "hybrid.py", *self.args, *options, "--source", self.source,
                          "--draft", self.target, "--final", self.target)
                altered = expected.replace("MIRA", "LIA").replace("Default", "Other").replace('end="4s"', 'end="3s"')
                self.target.write_bytes(altered.encode())
                self.call(*CLI, self.source, self.target, *self.args, "--compare", fail=True)

    def test_protection(self):
        self.setup_project("anime", ["ttml", "ssa"])
        self.pair("ssa", SSA)[0]["target"] = "Vá!"
        self.apply(True)
        self.pair("ttml", TT)[0]["target"] = "x"*45
        self.apply(True)
        for text in [TT.replace("<span ", '<span begin="1s" '), TT.replace("<head>", "<head><image/>"),
                     "<!DOCTYPE tt>"+TT, TT.replace('end="4s"', 'end="1s"')]:
            self.source.write_bytes(text.encode())
            self.call(*CLI, self.source, self.base/"bad.json", *self.args, fail=True)

    def test_profile_and_speed(self):
        self.setup_project("anime", ["ttml"])
        self.pair("ttml", TT)[-1]["target"] = "x"*36
        self.apply(True)
        self.data["segments"][-1]["target"] = "Vá!"
        self.args.extend(["--profile", "wrong"])
        self.apply(True)

    def test_script_structure(self):
        self.setup_project("screenplay", ["fountain", "fdx"])
        self.pair("fountain", FOUNTAIN)[-1]["target"] = "Vá!"
        self.apply(True)
        self.pair("fdx", FDX)[2]["target"] = "baixinho"
        self.apply(True)
        self.data["segments"][2]["target"] = "(baixinho)"
        self.data["segments"][0]["role"] = "Dialogue"
        self.apply(True)
