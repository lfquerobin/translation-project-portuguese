import hashlib
import json
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "src/translation_project/audiovisual.py"


class Coverage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.src, self.out, self.inv = root/"clip.mkv", root/"final.ass", root/"audit.json"
        self.src.write_bytes(b"fixture")
        self.out.write_text("[Events]\nFormat: Layer, Start, End, Style, Text\n"
                            "Dialogue: 0,0:00:00.00,0:00:02.00,Placa,Thank\\Nyou\n", "utf8")
        self.item = dict(id="A", position="top", kind="emotion", original="ありがとう",
                         translation="Thank you", state="translated", proof="frame 3",
                         events=[1], range=[0, 2000])
        self.data = dict(unit="test", items=[self.item], pending=[], duration_ms=2000,
                         duration_evidence="2s", audio_track="ja", independent_report="audit.md",
                         final_review="final.md", layout_check="frames", technical_check="qa",
                         simultaneous_check="no overlap", reviewers=["A", "B", "C", "D"])
        for key in ("raw", "rendered", "listened", "text", "omissions"):
            self.data[key] = [[0, 2000, key]]
        self.bind()

    def bind(self):
        self.data.update(source_sha256=hashlib.sha256(self.src.read_bytes()).hexdigest(),
                         output_sha256=hashlib.sha256(self.out.read_bytes()).hexdigest())

    def run_case(self, expected=1, profile="anime"):
        self.inv.write_text(json.dumps(self.data), "utf8")
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", SCRIPT, "visual", self.src,
                            self.out, "--inventory", self.inv, "--profile", profile],
                           encoding="utf8", capture_output=True)
        self.assertEqual(p.returncode, expected, p.stderr or p.stdout)
        self.assertNotIn("Traceback", p.stderr)
        if expected != 2:
            result = json.loads(p.stdout)
            self.assertEqual(result["ready_for_review"], expected == 0)
            return result

    def test_profiles(self):
        for profile in ("anime", "filme", "serie"):
            self.assertEqual(self.run_case(0, profile)["inventory"], {"translated": 1})

    def test_gaps_and_transcript(self):
        self.data["raw"] = [[500, 1000, "B"], [0, 800, "A"], [1100, 2000, "C"]]
        self.data["transcribed"] = self.data.pop("listened")
        r = self.run_case()
        self.assertEqual(r["visual"]["raw"]["gaps"], [[1000,1100]])
        self.assertEqual(r["audio"]["covered"], 0)
        self.assertIn("listened", r["blockers"])

    def test_unmatched_and_incomplete(self):
        self.item["state"] = "skip"
        self.item["reason"] = "decoration"
        self.data["reviewers"][-1] = "a"
        self.data["pending"] = ["background"]
        self.data["rendered"] = []
        self.data["omissions"] = []
        self.assertTrue({"A:skip", "unlinked:1", "reviewers", "pending", "rendered", "omissions"}
                        <= set(self.run_case()["blockers"]))

    def test_changed_output_and_bad_link(self):
        self.out.write_text(self.out.read_text("utf8").replace("Thank", "See"), "utf8")
        self.assertEqual(set(self.run_case()["blockers"]), {"output_sha256", "A:text"})
        self.item["events"] = [2]
        self.assertIn("A:events", self.run_case()["blockers"])
        self.data["items"].append(self.item)
        self.run_case(2)

    def test_invalid_and_missing(self):
        self.data["raw"] = [[0, 2001, "bad"]]
        self.run_case(2)
        self.data["raw"] = []
        self.data["items"] = []
        self.assertIn("empty_reason", self.run_case()["blockers"])

    def test_peak_and_nonoverlapping_event(self):
        self.out.write_text(self.out.read_text("utf8").replace("0:00:02.00", "0:00:01.00")
                            + "Dialogue: 0,0:00:00.20,0:00:02.00,Default,Now we can go home.\n", "utf8")
        self.bind()
        self.item["range"] = [1000, 2000]
        result = self.run_case()
        self.assertIn("A:timing", result["blockers"])
        self.assertIn("warning_review", result["blockers"])
        peak, = result["technical"]["peaks"]
        self.assertEqual((peak["start"], peak["end"], peak["events"]), (200, 1000, [1, 2]))

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg")
    def test_scan_cut_batch_and_preservation(self):
        clip, frames = self.src.parent/"cuts.mkv", self.src.parent/"frames"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                        "color=black:s=160x90:r=25:d=0.72", "-f", "lavfi", "-i",
                        "color=white:s=160x90:r=25:d=1.28", "-filter_complex",
                        "[0:v][1:v]concat=n=2:v=1:a=0", "-c:v", "ffv1", clip], check=True)
        args = [sys.executable, "-B", SCRIPT, "scan", clip, frames, "--ffmpeg", "ffmpeg",
                "--start-ms", "120", "--end-ms", "1600"]
        subprocess.run(args, capture_output=True, check=True)
        index = frames/"index.jsonl"
        before = index.read_bytes()
        times = [json.loads(row)["ms"] for row in before.splitlines()]
        self.assertEqual(times[0], 120)
        self.assertIn(720, times)
        self.assertTrue(1000 < times[-1] < 1600)
        self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
        self.assertEqual(index.read_bytes(), before)

    def test_image_only(self):
        self.src = self.src.rename(self.src.with_suffix(".png"))
        self.out = self.out.rename(self.out.with_suffix(".html"))
        for key in ("raw", "rendered", "text", "omissions"):
            self.data[key] = [[0, 1, "page"]]
        for key in ("listened", "duration_ms", "audio_track", "simultaneous_check"):
            del self.data[key]
        self.assertIn("A:region", self.run_case(1, "image")["blockers"])
        self.item["region"] = "block 1"
        self.assertIsNone(self.run_case(0, "image")["audio"])
        self.src = self.src.rename(self.src.with_suffix(".md"))
        self.run_case(2, "image")
