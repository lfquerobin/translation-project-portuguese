"""Configuration, branching choices and verified delivery from original scenes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "src/translation_project"
CLI = ["-m", "src.translation_project", "jogos"]
RPY = '''define m = Character("Mira")
label start:
    $ ready = "locked"
    m "Hi, [hero]!"
    menu:
        "Open" if ready:
            m "{i}Go!{/i}"
            jump pier
        "Wait":
            jump lake
label pier:
    return
label lake:
    return
'''
YARN = """title: Harbor
tags: intro
---
Mira: Hi, {$hero}! #line:hello
-> Open <<if $ready>>
    Mira: Go!
    <<jump Pier>>
-> Wait
    <<jump Lake>>
===
"""
INK = """VAR ready = true
=== harbor ===
Hi, {hero}! # opening
* {ready} [Open] -> pier
+ [Wait] -> lake
=== pier ===
Go!
-> END
=== lake ===
-> END
"""
TWEE = """:: StoryTitle
Paper Harbor
:: StoryData
{"start":"Harbor"}
:: Harbor [night]
Hi, $hero!
[[Open->Pier]] [[Lake<-Wait]]
:: Pier
Go!
[[Harbor]]
:: Lake
[[Harbor]]
"""


def event(code, *args, indent=0):
    return dict(code=code, indent=indent, parameters=list(args))


RPG = json.dumps({"events": [None, {"id": 1, "name": "internal", "pages": [{"list": [
    event(101, "face", 0, 0, 2, "Mira"), event(401, r"Hi, \N[1]!"), event(102, ["Open", "Wait"], 1, 0),
    event(402, 0, "Open"), event(401, "Go!", indent=1), event(402, 1, "Wait"),
    event(355, "run('Wait')", indent=1), event(404), event(0)]}]}]})
SCENES = dict(rpy=RPY, ink=INK, yarn=YARN, twee=TWEE, tw=TWEE, json=RPG)
WORDS = {"Open": "Abrir", "Wait": "Esperar", "Go!": "Vá!", "{i}Go!{/i}": "{i}Vá!{/i}"}


def translate(value):
    return WORDS.get(value, value.replace("Hi,", "Oi,"))


class Games(unittest.TestCase):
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

    def setup_project(self, profile, fmt, limit=32, fail=False):
        req = self.base / "request.json"
        req.write_text(json.dumps(dict(work="Paper Harbor", edition="A", profile=profile, confirm=True,
                                  answers=dict(delivery="document", formats=fmt, game_limit=limit,
                                               source_language="en", target_language="pt-BR"))))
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
        self.setup_project("visual-novel", ["rpy", "ink", "yarn", "twee", "tw"])
        for fmt, text in SCENES.items():
            if fmt == "json":
                self.setup_project("game", ["json"])
            with self.subTest(fmt=fmt):
                rows = self.pair(fmt, text)
                self.assertEqual(sorted(r["source"] for r in rows if r["role"] == "choice"), ["Open", "Wait"])
                self.assertEqual(len(rows), 5 if fmt == "json" else 4)
                if fmt in ("json", "rpy", "yarn"):
                    self.assertTrue(any(r["route"] for r in rows))
                original = self.source.read_bytes()
                self.apply()
                self.assertEqual(original, self.source.read_bytes())
                expected = original.decode().replace("Hi,", "Oi,").replace("Go!", "Vá!").replace(
                    "Open", "Abrir").replace("Wait", "Esperar").replace("run('Esperar')", "run('Wait')")
                self.assertEqual(self.target.read_bytes(), expected.encode())
                self.call(*CLI, self.source, self.target, *self.args, "--compare")
                self.call(SCRIPTS / "hybrid.py", *self.args, "--source", self.source,
                          "--draft", self.target, "--final", self.target)

    def test_guards(self):
        self.setup_project("game", ["rpy"], 18)
        rows = self.pair("rpy", RPY)
        for bad in ("Oi!", "Oi [other]!", "X"*25 + "[hero]", 'Oi, [hero]"', "[hero]\nreturn"):
            rows[0]["target"] = bad
            self.apply(True)
        rows[0]["target"] = "Oi, [hero]!"
        self.apply()
        self.target.write_bytes(self.target.read_bytes().replace(b"jump lake", b"jump pier"))
        self.call(*CLI, self.source, self.target, *self.args, "--compare", fail=True)
        self.call(SCRIPTS / "hybrid.py", *self.args, "--source", self.source,
                  "--draft", self.target, "--final", self.target, fail=True)

    def test_database(self):
        self.setup_project("game", ["json"])
        rows = self.pair("json", '[null,{"id":1,"name":"Open","description":"Wait","note":"Wait","iconIndex":3}]')
        self.assertEqual([r["role"] for r in rows], ["name", "description"])
        self.apply()
        item = json.loads(self.target.read_bytes())[1]
        self.assertEqual((item["name"], item["note"]), ("Abrir", "Wait"))

    def test_configuration(self):
        self.setup_project("document", ["rpy"], fail=True)
        self.setup_project("game", ["ink"], limit=-1, fail=True)
        self.setup_project("game", ["ink"])
        bad = self.base/"bad.json"
        bad.write_text(RPG)
        self.call(*CLI, bad, self.base/"plan.json", *self.args, fail=True)

    def test_branch_integrity(self):
        self.setup_project("game", ["json", "twee", "ink", "yarn"])
        for fmt, before, after in [("json", "run('Wait')", "run('Open')"),
                                   ("twee", "->Pier", "->Lake"), ("ink", "-> pier", "-> lake"),
                                   ("yarn", "$ready", "$other")]:
            with self.subTest(fmt=fmt):
                rows = self.pair(fmt, SCENES[fmt])
                if fmt == "ink":
                    self.assertEqual(rows[1]["destination"], "pier")
                self.apply()
                raw = self.target.read_bytes()
                self.assertIn(before.encode(), raw)
                self.target.write_bytes(raw.replace(before.encode(), after.encode()))
                self.call(*CLI, self.source, self.target, *self.args, "--compare", fail=True)

    def test_stale_and_incomplete(self):
        self.setup_project("visual-novel", ["rpy"])
        rows = self.pair("rpy", RPY)
        rows[0]["route"] = [99]
        self.apply(True)
        rows[0]["route"] = []
        rows.pop()
        self.apply(True)
        self.source.write_bytes(b"label x:\n    $ counter = 1\n")
        self.call(*CLI, self.source, self.target.with_suffix(".json"), *self.args, fail=True)
