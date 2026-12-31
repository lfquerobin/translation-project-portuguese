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

    def seal(self, still=False):
        import runpy
        av = runpy.run_path(str(SCRIPT))
        root = self.src.parent/"private"
        self.inv = root/"inventory.json"
        av["prepare"](self.src, root, None if still else shutil.which("ffmpeg"), still)
        self.data.update(seals={}, reviewed_sha256=self.data["output_sha256"],
                         independent_report="See sealed omissions report.",
                         technical_check="All events parsed and timed.",
                         layout_check="Checked title in the rendered frame.",
                         simultaneous_check="No competing dialogue at the title.",
                         final_review="Read final copy against the original.",
                         reviewers=["alpha1", "beta2", "gamma3", "delta4"])
        for role, person in zip(av["ROLES"], self.data["reviewers"]):
            report = dict(agent=person, source_sha256=self.data["source_sha256"],
                          finding=role+" signed, check the opening sign.", exposed=False)
            if role == "omissions":
                report["measurements"] = {"A": dict(first="f1", last="f50", range=[0, 2000],
                                                    original=self.item["original"])}
            (root/role/"report.json").write_text(json.dumps(report), "utf8")
            self.data["seals"][role] = av["freeze"](root, role)["sha256"]
            with self.assertRaises(FileExistsError):
                av["freeze"](root, role)

    def test_e01_minimal_overlap_and_source_clock(self):
        self.item["range"] = [1999, 3499]
        self.data["duration_ms"] = 3500
        r = self.run_case()
        self.assertIn("A:overlap", r["blockers"])
        self.assertEqual(r["timings"]["A"]["common_ms"], 1)
        self.item["range"] = [2000, 3500]
        self.assertIn("A:timing", self.run_case()["blockers"])

    def test_e01_handwriting_and_reused_cue(self):
        self.data["items"].append(dict(self.item, id="B", original="別の文字"))
        self.assertIn("duplicate:1", self.run_case()["blockers"])
        for item in self.data["items"]:
            item["group_reason"] = "One sign repeated on both sides."
        self.assertNotIn("duplicate:1", self.run_case()["blockers"])
        self.item["translation"] = "Wrong text"
        self.assertIn("A:text", self.run_case()["blockers"])

    def test_e01_missing_handwriting_even_without_sign_event(self):
        self.seal(still=True)
        self.data.update(items=[], empty_reason="Only the dialogue was visible.")
        self.out.write_text(self.out.read_text("utf8").replace("Placa", "Default"), "utf8")
        self.bind()
        blockers = self.run_case()["blockers"]
        self.assertIn("A:unmapped", blockers)
        self.assertIn("final_evidence", blockers)
        self.assertNotIn("unlinked:1", blockers)

    def test_e01_long_menu_and_specific_warning_decisions(self):
        self.item["translation"] = "Menu " * 16
        self.assertIn("A:alternatives", self.run_case()["blockers"])
        import runpy
        qa = dict(limits={"cps":17}, issues=[dict(code="speed", cue=2)],
                  peaks=[dict(start=223810, end=225480, events=list(range(43,51)), cps=108.4)])
        issues = []
        data = dict(warning_review="All warnings were checked.",
                    decisions={"speed:2": "Short dialogue reviewed in playback."})
        runpy.run_path(str(SCRIPT))["decisions"](qa, data, {}, issues)
        self.assertEqual(issues, ["decision:peak:223810-225480"])
        self.assertEqual(qa["peaks"][0]["excess_chars"], 152.64)

    def test_e02_exposed_review_and_changed_evidence(self):
        self.seal(still=True)
        import runpy
        check = runpy.run_path(str(SCRIPT))["check_report"]
        path = self.inv.parent/"sealed/omissions.json"
        row = json.loads(path.read_bytes())
        for change in [dict(exposed=True), dict(agent="omissoes"), dict(finding="OK")]:
            with self.assertRaises(ValueError):
                check(dict(row, **change), "omissions", self.data["source_sha256"])
        self.item["range"] = [1, 2000]
        self.assertIn("A:measurement", self.run_case()["blockers"])
        path.write_text("{}", "utf8")
        self.assertIn("seal:omissions", self.run_case()["blockers"])

    def test_e03_document_and_silent_claim(self):
        self.item["document"] = True
        self.data["no_audio_reason"] = "No audio was heard during the scan"
        del self.data["listened"]
        self.assertTrue({"audio_track", "media_probe", "listened", "A:alternatives"}
                        <= set(self.run_case()["blockers"]))
        self.item.update(live_text="Read the short note.", pause_text="Read the complete document.",
                         choice_reason="Avoid spoiling the message.")
        self.assertNotIn("A:alternatives", self.run_case()["blockers"])
        self.item["pause_text"] = self.item["live_text"]
        self.assertIn("A:alternatives", self.run_case()["blockers"])

    def test_e02_e03_peak_duration_and_priority(self):
        import runpy
        qa = dict(limits={"cps":17}, issues=[], peaks=[
            dict(start=535200, end=535390, events=[1, 2], cps=37.03),
            dict(start=1539960, end=1541430, events=[3, 4, 5, 6, 7], cps=146.27)])
        issues = []
        runpy.run_path(str(SCRIPT))["decisions"](qa, {}, {1:["info"], 3:["plot"]}, issues)
        self.assertEqual([p["duration_ms"] for p in qa["peaks"]], [190,1470])
        self.assertEqual(qa["over_limit_ms"], 1660)
        self.assertEqual(qa["review_order"], [1539960,535200])
        self.assertEqual(len(issues), 2)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg")
    def test_e03_real_probe_and_archive(self):
        self.src = self.src.with_name("voice.mkv")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=160x90:d=2",
                        "-f", "lavfi", "-i", "anullsrc=d=2", "-c:a", "pcm_s16le", "-c:v", "ffv1",
                        self.src], check=True)
        self.bind()
        self.seal()
        self.data.update(no_audio_reason="Silent track misidentified as absent", audio_track="0:1",
                         listening_test="Synthetic silence at first frame")
        self.assertIn("audio_track", self.run_case()["blockers"])
        del self.data["no_audio_reason"]
        for _ in range(2):
            self.run_case(0)
        saved = list((self.inv.parent/"versions").glob("*/delivery.ass"))
        self.assertEqual(len(saved), 3)
        self.assertTrue(all(p.read_bytes() == self.out.read_bytes() for p in saved))

    def run_case(self, expected=1, profile="anime"):
        self.inv.write_text(json.dumps(self.data), "utf8")
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", SCRIPT, "visual", self.src,
                            self.out, "--inventory", self.inv, "--profile", profile,
                            *(["--ffmpeg", shutil.which("ffmpeg")] if self.src.name == "voice.mkv" else [])],
                           encoding="utf8", capture_output=True)
        self.assertEqual(p.returncode, expected, p.stderr or p.stdout)
        self.assertNotIn("Traceback", p.stderr)
        if expected != 2:
            result = json.loads(p.stdout)
            self.assertEqual(result["ready_for_review"], expected == 0)
            return result

    def test_profiles(self):
        for profile in ("anime", "filme", "serie"):
            r = self.run_case(1, profile)
            self.assertEqual(r["inventory"], {"translated": 1})
            self.assertIn("media_probe", r["blockers"])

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
        self.assertTrue({"output_sha256", "A:text"} <= set(self.run_case()["blockers"]))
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
        self.assertIn("decision:peak:200-1000", result["blockers"])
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
        args[5] = frames.parent/"focus"
        subprocess.run(args+["--focus"], capture_output=True, check=True)
        self.assertGreater(len((args[5]/"index.jsonl").read_bytes().splitlines()), len(times))

    def test_handwriting_ocr_retry(self):
        import runpy
        from unittest.mock import patch
        retry = runpy.run_path(str(SCRIPT))["retry_ocr"]
        retry.__globals__["execute_media"] = lambda cmd, *a, **kw: subprocess.run(cmd, **kw)
        responses = [subprocess.CompletedProcess([], 0, stdout=b) for b in
                     (b"", b"filtered", b"candidate")]
        with patch("subprocess.run", side_effect=responses) as run:
            result = retry("ffmpeg", "ocr", self.src, "jpn")
            self.assertEqual(result["ocr_retry"], "candidate")
            self.assertTrue(result["manual"])
            self.assertIn("transpose", " ".join(run.call_args_list[1].args[0]))
            self.assertEqual(run.call_args.kwargs["input"], b"filtered")
        responses[0].stdout = b"long but unreliable"
        with patch("subprocess.run", side_effect=responses):
            self.assertEqual(retry("ffmpeg", "ocr", self.src, "jpn", force=True)["ocr_retry"],
                             "candidate")

    def test_image_only(self):
        self.src = self.src.rename(self.src.with_suffix(".png"))
        self.out = self.out.rename(self.out.with_suffix(".html"))
        for key in ("raw", "rendered", "text", "omissions"):
            self.data[key] = [[0, 1, "page"]]
        for key in ("listened", "duration_ms", "audio_track", "simultaneous_check"):
            del self.data[key]
        self.assertIn("A:region", self.run_case(1, "image")["blockers"])
        self.item["region"] = "block 1"
        self.seal(still=True)
        self.assertIsNone(self.run_case(0, "image")["audio"])
        self.src = self.src.rename(self.src.with_suffix(".md"))
        self.run_case(2, "image")
