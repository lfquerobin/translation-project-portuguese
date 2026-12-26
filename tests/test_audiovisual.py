import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "src/translation_project/audiovisual.py"


class Subtitles(unittest.TestCase):
    def check_file(self, text, ext="srt", profile="anime", source=None, status=0, options=()):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ("sub." + ext)
            path.write_text(text, encoding="utf-8-sig")
            cmd = [sys.executable, "-B", str(SCRIPT), str(path), "--perfil", profile, *options]
            if source is not None:
                ref = path.with_name("base." + ext)
                ref.write_text(source, encoding="utf-8")
                cmd.extend(["--fonte", str(ref)])
            result = subprocess.run(cmd, capture_output=True)
            self.assertEqual(result.returncode, status, result.stderr or result.stdout)
            self.assertEqual(path.read_text(encoding="utf-8-sig"), text)
            if status != 2:
                return json.loads(result.stdout)["counts"]

    def test_profiles(self):
        text = "1\n00:00:00,000 --> 00:00:01,000\n<i>123456789012345678</i>"
        self.assertEqual(self.check_file(text, profile="filme"), {"cps": 1})
        self.assertEqual(self.check_file(text, profile="serie"), {})
        self.assertEqual(self.check_file(text, options=["--estrito"], status=1), {"cps": 1})
        self.assertEqual(self.check_file(text, options=["--cps", "18"]), {})
        self.check_file(text, options=["--max-ms", "200"], status=2)

    def test_webvtt(self):
        text = "WEBVTT\n\nNOTE meta\n\nX\n00:00.000 --> 00:01.000 line:0\n<v A>é &amp; b"
        self.assertEqual(self.check_file(text, "vtt", options=["--cps", "5"]), {})
        self.assertEqual(self.check_file(text, "vtt", source=text.replace("<v A>", "<v B>"),
                                         status=1), {"controls": 1})

    def test_structure(self):
        text = "1\n00:00:00,000 --> 00:00:01,000\nA"
        self.assertEqual(self.check_file(text, source=text.replace("01,", "02,") + "\n\n" + text,
                                         status=1), {"timing": 1, "count": 1})
        self.assertEqual(self.check_file(text.replace("01,", "00,").replace("A", "<b></b>"),
                                         status=1), {"empty": 1, "interval": 1})
        for broken in ("", "A", text.replace("01,", "60,"), text + "\n" + text):
            self.check_file(broken, status=2)

    def test_ass(self):
        head = "[Events]\nFormat: Layer, Start, End, Style, Text\n"
        line = "Dialogue: 0,0:00:00.00,0:00:01.00,Default,"
        text = head + line + r"{\an8}a,b\Nc" + "\n" + line + "x"
        self.assertEqual(self.check_file(text, "ass", options=["--cps", "4"]), {"combined_cps": 1})
        self.assertEqual(self.check_file(text.replace("an8", "an2"), "ass", source=text,
                                         status=1), {"controls": 1, "overlap": 1})
        self.check_file(head + line + r"{\p1}m 0 0", "ass", status=2)

    def test_nested(self):
        text = ("1\n00:00:00,000 --> 00:00:09,000\n" + "A"*41 +
                "\nb\nc\n\n2\n00:00:05,000 --> 00:00:06,000\nb"
                "\n\n3\n00:00:03,000 --> 00:00:04,000\nc")
        self.assertEqual(self.check_file(text), {"duration_ms": 1, "width": 1,
                                                 "lines": 1, "order": 1, "overlap": 2})

    def test_joint_load(self):
        text = "1\n00:00:01,000 --> 00:00:02,000\n123456789\n\n"
        result = self.check_file(text + text.replace("789", "780"))
        self.assertEqual(result, {"combined_cps": 1, "overlap": 1})

    def test_hidden_and_markup(self):
        text = "1\n00:00:01,000 --> 00:00:02,000\n"
        self.assertEqual(self.check_file(text+"\u200b", status=1), {"empty": 1})
        self.check_file(text+"<i>Hi", status=2)
        self.check_file("WEBVTT\n\n00:01.000 --> 00:02.000 line:abc\nHi", "vtt", status=2)
        self.assertEqual(self.check_file(text+"Hi", source=text+"\u200fHi", status=1),
                         {"direction": 1})

    def test_terms_and_continuity(self):
        one = "1\n00:00:01,000 --> 00:00:03,000\n"
        two = "\n\n2\n00:00:04,000 --> 00:00:06,000\n"
        ref = one+"[A] Who…"+two+"The queen!"
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder)/"terms.json"
            file.write_text('{"queen":["rainha"]}', encoding="utf8")
            opts = ["--glossario", str(file)]
            self.assertEqual(self.check_file(one+"Rainha"+two+"Ela!", source=ref, options=opts),
                             {"term": 1, "anticipation": 1, "speaker": 1, "pause": 1})
            self.assertEqual(self.check_file(one+"[A] Quem…"+two+"A rainha!", source=ref,
                                             options=opts), {})
            self.check_file(one+"Hi", status=2, options=opts)
            self.assertIn("duplicate", self.check_file(one+"Hi"+two+"Hi", source=ref))
            file.write_text('{"queen":["rainha"],"reine":["rainha"]}', encoding="utf8")
            got = self.check_file(one+"Rainha"+two+"A rainha!", source=one+"reine"+two+"queen",
                                  options=opts)
            self.assertEqual(got, {})

    def test_coordinates(self):
        head = "[Events]\nFormat: Layer, Start, End, Style, Text\n"
        line = "Dialogue: 0,0:00:01.00,0:00:03.00,Default,"
        first = head+line+r"{\an7\pos(100,100)}Hi"+"\n"+line
        self.assertEqual(self.check_file(first+r"{\an7\pos(800,100)}Hi", "ass"), {})
        for tag in (r"{\an8\pos(100,100)}", r"{\an7\move(0,100,200,100)}"):
            self.assertEqual(self.check_file(first+tag+"Hi", "ass"), {"collision": 1})
        self.check_file(first+r"{\pos(10)}Hi", "ass", status=2)
        self.check_file(first+r"{\i1Hi", "ass", status=2)
        self.check_file(first.replace("0,", "x,", 1)+"Hi", "ass", status=2)

    def test_styles(self):
        text = ("[V4+ Styles]\nFormat: Name, Fontsize, Alignment\nStyle: Base,36,2\n"
                "[Events]\nFormat: Layer, Start, End, Style, Text\n"
                "Dialogue: 0,0:00:00.00,0:00:02.00,Base,Hi")
        self.assertEqual(self.check_file(text, "ass", source=text.replace("36","96"), status=1),
                         {"style": 1})
        self.check_file(text.replace(",Base,", ",Missing,"), "ass", status=2)
