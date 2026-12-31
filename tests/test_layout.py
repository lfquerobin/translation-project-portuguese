import copy
import json
from pathlib import Path
import runpy
import tempfile
import unittest

AV = runpy.run_path(str(Path(__file__).resolve().parents[1] / "src/translation_project/audiovisual.py"))


class Layout(unittest.TestCase):
    def test_presets_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in AV["LAYOUT_LEVELS"]:
                path = Path(tmp) / (name + ".json")
                self.assertEqual(AV["main"](["layout", name, str(path), "--reference", "Sample"]), 0)
                got = AV["check_layout"](json.loads(path.read_bytes()))
                self.assertEqual(got["reference"], "Sample")
                self.assertFalse(got["features"]["karaoke"])
                self.assertEqual(got["features"]["transparency"], name in ("hybrid", "immersive"))

    def test_custom_strict(self):
        config = AV["layout_profile"]("custom")
        config["features"]["lighting"] = True
        self.assertTrue(AV["scene_layout"](config, {})["features"]["lighting"])
        for value in (1, "yes", None):
            config["features"]["lighting"] = value
            with self.assertRaises(ValueError):
                AV["check_layout"](config)

    def test_reject_drift(self):
        for key, value in (("version", True), ("reference", []), ("extra", True), ("profile", "unknown")):
            with self.assertRaises(ValueError):
                AV["check_layout"](dict(AV["layout_profile"]("basic"), **{key:value}))

    def test_hybrid(self):
        profile = AV["layout_profile"]("hybrid")
        with self.assertRaises(ValueError):
            AV["scene_layout"](profile, {})
        for level, name in (("simple", "intermediate"), ("complex", "immersive")):
            chosen = AV["scene_layout"](profile, {"complexity": level})
            self.assertEqual(chosen["profile"], name)
            self.assertEqual(chosen["features"]["masks"], level == "complex")
            self.assertEqual(profile["profile"], "hybrid")

    def test_evidence(self):
        config = AV["layout_profile"]("immersive", "Example")
        result = dict(plan=dict(layout=config, shots=[dict(mode="integrated",track="hud")]),
                      frames=[dict(layout=config)])
        ref = dict(layout=copy.deepcopy(config))
        issues = []
        AV["layout_review"](result, ref, issues)
        self.assertTrue({"layout:preview", "layout:motion", "layout:compare", "layout:reference",
                         "layout:1:transparency", "layout:1:tracking", "layout:1:clipping"} <= set(issues))
        ref.update(preview="approved", compare="Checked both frames", motion="Checked each cut",
                   tracks={"hud":"Followed the highlighted line"}, reference="Compared with reference",
                   surfaces={"1":{key:"Checked evidence for "+key for key in config["features"]}})
        issues.clear()
        AV["layout_review"](result, ref, issues)
        self.assertEqual(issues, ["interface:evidence"])
        ref["layout"]["features"]["masks"] = False
        AV["layout_review"](result, ref, issues)
        self.assertIn("layout:changed", issues)

    def test_legacy(self):
        issues = []
        AV["layout_review"]({"plan":{}}, {}, issues)
        self.assertFalse(issues)
        AV["layout_review"]({"plan":{}}, {"layout":AV["layout_profile"]("basic")}, issues)
        self.assertIn("layout:missing", issues)


class Interface(unittest.TestCase):
    def setUp(self):
        self.cfg = AV["layout_profile"]("immersive")
        self.licenses = [dict(kind=k, name=k, license="Test", source="Local",
                              commercial=True, delivery="external", terms="Reviewed for commercial use")
                         for k in ("font", "code")]
        self.plan = dict(pts_ms=[533408, 533450, 533491], first_frame=12789, fps=[24000,1001],
                         end_ms=533533, layers=["Panel"], mask_style="V", left=100,
                         right_min=300, licenses=self.licenses)
        self.sample = r"""Style: V,Arial
Dialogue: 0,0:08:53.45,0:08:53.49,V,,0,0,0,,{\p2}m0 0l5 5 9 2
Dialogue: 2,0:08:53.45,0:08:53.49,Panel,,0,0,0,,{\an4\pos(160,60)\fnArial\fs31\b1\fscx95\clip(m 100 0 l 400 0 400 100 100 100)}Item
Dialogue: 0,0:08:53.45,0:08:53.49,Default,,0,0,0,,Unchanged"""

    def test_defaults_and_resume(self):
        self.assertEqual(self.cfg["render"], "full")
        old = dict(self.cfg)
        old.pop("render")
        self.assertEqual(AV["check_layout"](old), old)
        with self.assertRaises(ValueError):
            AV["check_layout"](dict(old, render=None))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"layout.json"
            AV["main"](["layout","hybrid",str(path),"--render","light"])
            cfg = AV["check_layout"](json.loads(path.read_bytes()))
            for complexity in ("simple","complex"):
                chosen = AV["scene_layout"](cfg,dict(complexity=complexity))
                self.assertEqual(chosen["render"],"light")
        self.assertEqual(AV["interface_copy"](self.sample,self.plan,self.cfg,Path(".")),
                         AV["interface_copy"](self.sample,self.plan,old,Path(".")))

    def test_clock_and_scope(self):
        output = AV["interface_copy"](self.sample,self.plan,self.cfg,Path("."))
        self.assertEqual(output.count("0:08:53.44"),2)
        self.assertIn("Liberation Sans", output)
        self.assertIn(self.sample.splitlines()[-1], output)
        self.assertEqual(len(AV["split_art"](output.splitlines()[1].split(",",9)[-1])[1]),1)
        for params in (dict(fps=[0,1]),dict(first_frame=-1),dict(pts_ms=[533408,533408])):
            with self.assertRaises(ValueError):
                AV["interface_clock"](dict(self.plan,**params))
        with self.assertRaises(ValueError):
            AV["interface_copy"](self.sample.replace("V,,","Default,,"),self.plan,self.cfg,Path("."))

    def test_known_frame_boundaries(self):
        pts = [round(i*1001/24) for i in range(12783,12917)]
        clock = AV["interface_clock"](dict(pts_ms=pts,first_frame=12783,fps=[24000,1001]))
        self.assertEqual([n for n,(x,y) in enumerate(clock.items(),1) if x!=y],[8,14,49,55,90,96,131])

    def test_license_gate(self):
        for change in (dict(commercial=False),dict(delivery="licensed"),dict(terms=""),
                       dict(commercial=1),dict(source="")):
            with self.assertRaises(ValueError):
                AV["interface_rights"]([dict(self.licenses[0],**change),self.licenses[1]])
        with self.assertRaises(ValueError):
            AV["interface_rights"](self.licenses+[dict(self.licenses[0],kind="model")])

    def test_fit(self):
        text = AV["interface_copy"](self.sample,self.plan,self.cfg,Path("."))
        lines = ["PlayResX: 1920","PlayResY: 1080"]+text.splitlines()
        def raster(h,data):
            im=bytearray(h*(h*16//9))
            im[(h//20)*(h*16//9)+round(200*h/1080)] = 255
            return im
        self.assertEqual(list(AV["interface_fit"](lines,self.plan,raster)),["1080"])
        self.assertEqual(len(AV["interface_fit"](lines,self.plan,raster,AV["RENDER_HEIGHTS"])),5)
        with self.assertRaises(ValueError):
            AV["interface_fit"]([l.replace("160,60","390,60") for l in lines],self.plan,raster)

    def test_routine_proof(self):
        result = dict(plan=dict(layout=self.cfg), ass_sha256="a"*64)
        row = dict(renderer="libass", height=1080, frames=3, clock=True, fit=True,
                   playback="pass", evidence="Checked transitions locally")
        proof = dict(render="full", ass_sha256="a"*64, licenses=self.licenses, frames=3,
                     cuts="Reviewed text edges", sync="Checked all timestamps", local=row)
        issues = []
        AV["interface_review"](result, proof, issues)
        self.assertEqual(issues, [])
        for change in [dict(licenses=[]), dict(sync=""), dict(cuts=""), dict(matrix={}),
                       dict(ass_sha256="b"*64), dict(render="light"), dict(local=None)] + [
                dict(local=dict(row, **bad)) for bad in
                [dict(renderer=""), dict(height=True), dict(frames=2), dict(clock=False),
                 dict(fit=False), dict(evidence=""), dict(playback="limited")]]:
            issues = []
            AV["interface_review"](result, dict(proof, **change), issues)
            self.assertTrue(issues, change)

    def test_render_scope(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "clip.mkv", "test.ass"):
                (folder/name).write_bytes(b"example")
            (folder/"plan.json").write_text(json.dumps(self.plan), "utf8")
            dest = folder/"out.json"
            args = list(map(str,[folder/"test.ass", folder/"clip.mkv", dest, "--plan",
                                 folder/"plan.json", "--fonts", folder]))
            def run(cmd, **kwargs):
                log = "fontselect: (Liberation Sans) LiberationSans-Bold\n"
                for pts in self.plan["pts_ms"]:
                    log += f"pts: {pts} t:0.01 avg:0.01\n"
                return SimpleNamespace(returncode=0, stdout=b"", stderr=log.encode())
            with patch("subprocess.run", side_effect=run) as proc, patch.dict(
                    AV["interface_test"].__globals__, interface_fit=lambda *a: {},
                    execute_media=lambda cmd, *a, **kw: __import__("subprocess").run(cmd, **kw)):
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    AV["interface_test"](args+["--image","local"])
                proc.assert_not_called()
                for flags, count in [([],1), (["--height","720"],1), (["--development"],5),
                                     (["--development","--image","local"],15)]:
                    proc.reset_mock()
                    AV["interface_test"](args+flags)
                    data = json.loads(dest.read_bytes())
                    self.assertEqual(len(data["results"]), count)
                    self.assertEqual(proc.call_count, count)
                    for call in proc.call_args_list:
                        cmd = call.args[0]
                        self.assertEqual(cmd[0]=="docker", count==15)
                        self.assertEqual("bench=start" in " ".join(cmd), count>1)
                    if count==1:
                        self.assertEqual(data["scope"], "local")
                        self.assertEqual(data["results"][0]["height"],720 if flags else 1080)
                        self.assertNotIn("peak_ms",data["results"][0])
                    dest.unlink()

    def test_compatibility(self):
        result=dict(plan=dict(layout=self.cfg),ass_sha256="a"*64)
        row=dict(frames=10,clock=True,fit=True,playback="pass",evidence="Measured and reviewed")
        proof=dict(render="full",ass_sha256="a"*64,licenses=self.licenses,frames=10,
                   cuts="Panel boundaries reviewed",sync="Compared both clocks",
                   matrix={e:{str(h):dict(row) for h in AV["RENDER_HEIGHTS"]} for e in AV["RENDER_ENGINES"]})
        for bad in [dict(proof,render="light"),dict(proof,ass_sha256="b"*64),dict(proof,matrix={})]:
            issues=[]
            AV["interface_review"](result,bad,issues)
            self.assertTrue(issues)
        test=proof["matrix"]["docker"]["1080"]
        test.update(playback="limited")
        issues=[]
        AV["interface_review"](result,proof,issues)
        self.assertEqual(issues,["interface:docker:1080"])
        test.update(fallback="Use the light version instead.")
        issues.clear()
        AV["interface_review"](result,proof,issues)
        self.assertFalse(issues)


class Operations(unittest.TestCase):
    def test_budget(self):
        from unittest.mock import patch
        with patch.dict("os.environ", clear=True):
            self.assertEqual(AV["resource_profile"](), "balanced")
        cap = AV["capacity"]
        self.assertEqual(cap("balanced", [], None, None), (2, 2))
        self.assertEqual(cap("performance", [dict(profile="eco", cpu=0, ram=1)], None, None), (1,2))
        for busy in [dict(cpu=35,ram=1), dict(cpu=0,ram=2048)]:
            self.assertEqual(cap("balanced", [dict(profile="balanced", **busy)], None, None), (1,1))
        self.assertEqual(cap("balanced", [], (1,0,1), (101,3,1)), (1,1))
        cmd = AV["bounded"](["ffmpeg", "-threads", "8", "-i", "a", "b"], 2)
        self.assertNotIn("8", cmd)
        self.assertEqual(cmd.count("-threads"), 2)

    def test_e01(self):
        Cue = AV["Cue"]
        events = [Cue(i*100, i*100+100, "texto", ({"style":"Tela"}, []), "2") for i in range(4)]
        config = dict(tracks={str(i):"chat0" for i in range(1,5)})
        events[3].start += 10
        logical, groups, kinds = AV["logical_reading"](events, config)
        self.assertEqual(groups, {1:[1,2,3]})
        self.assertEqual(logical[0].end, 300)
        self.assertEqual(events[0].end, 100)
        self.assertEqual(kinds[1], "interface")
        calls = []
        AV["simultaneous"]([events[0]]*25, [1]*25, dict(cps=17), lambda *a: None,
                           lambda *a: calls.append(a))
        self.assertEqual(len(calls), 300)
        qa = dict(limits={}, peaks=[], groups={}, issues=[dict(code="cps",cue=1)],
                  required_decisions={"cps:1":[1]})
        data = dict(reading={},decisions={"cps:1":"reviewed"})
        bind = AV["bind_decisions"]
        bind(qa,data,events,None,[])
        data["decision_keys"] = qa["decision_keys"]
        issues = []
        events[2].text = "other"
        bind(qa,data,events,None,issues)
        self.assertFalse(issues)
        events[1].start = 80
        bind(qa,data,events,None,issues)
        self.assertEqual(issues, ["stale:cps:1"])

    def test_pair_proof_and_glyphs(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path, proof = folder/"sample.ass", folder/"qa.json"
            fonts = folder/"fonts"
            fonts.mkdir()
            font = fonts/"test.ttf"
            font.write_bytes(b"first")
            header = ("[Script Info]\nPlayResX: 4\nPlayResY: 2\n[Events]\n"
                      "Format: Layer, Start, End, Style, Text\n")
            rows = [f"Dialogue: 0,0:00:0{n}.00,0:00:0{n+1}.00,Tela,{{\\frz21}}{c}\n"
                    for n, c in [(0,"A"),(0,"B"),(1,"C"),(1,"D")]]
            path.write_text(header+"".join(rows), "utf8")
            def fake(cmd, stage, cwd, **kw):
                letter = (cwd/"cue.ass").read_text("utf8").strip()[-1]
                # Same bounding boxes for both diagonals, only C/D share ink.
                left = bytes([255,0,0,0,0,0,0,255])
                right = bytes([0,0,0,255,255,0,0,0])
                return SimpleNamespace(returncode=0, stdout=right if letter=="B" else left)
            def run(previous=None):
                render = AV["renderer"](path, Path(__file__), fonts=fonts, previous=previous)
                self.assertFalse(render(1,2,0,1000))
                self.assertTrue(render(3,4,1000,2000))
                report = render.report
                report["proof"] = AV["fingerprint"]([report["scope"], report["pairs"]])
                return report
            with patch.dict(AV["renderer"].__globals__, media_run=fake):
                report = run()
                proof.write_text(json.dumps(dict(geometry=report)), "utf8")
                self.assertEqual(run(proof)["reused"], 2)
                path.write_text((header+"".join(rows)).replace("}D","}E"), "utf8")
                self.assertEqual(run(proof)["reused"], 1)
                font.write_bytes(b"second")
                self.assertEqual(run(proof)["reused"], 0)
                report["pairs"].clear()
                proof.write_text(json.dumps(dict(geometry=report)), "utf8")
                with self.assertRaisesRegex(ValueError, "proof"):
                    run(proof)
