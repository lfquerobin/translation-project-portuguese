"""Synthetic ASS fixtures, including vector masks and repeated copies."""
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "src/translation_project/audiovisual.py"
AV = runpy.run_path(str(SCRIPT))
HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 640
PlayResY: 360
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,36,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,2,10,10,15,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ROW = "Dialogue: 0,0:00:00.00,0:00:02.00,Default,,0,0,0,,"
ART = r"{\p1}m 0 0 l 100 0 100 64 0 64{\p0}"
COPY = dict(id="label", main=1, events=[1, 2, 3], reason="Two copies backed by a painted panel.")


class Scene(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/"clip.ass"

    def sample(self, *words):
        self.path.write_text(HEADER+"".join(ROW+w+"\n" for w in words), "utf8")

    def test_mixed_vectors_and_original_numbers(self):
        self.sample("Hello", ART, ART+"Hello", r"A{\p1}m 0 0 l 0 2 3 3{\p0}B")
        r, cues, _, _ = AV["scene_read"](self.path, {})
        self.assertEqual([c.text for c in cues], ["Hello","","Hello","AB"])
        self.assertEqual((r["events"],r["vectors"],r["messages"]),(4,3,3))
        qa = AV["audit"](cues, "anime")
        self.assertFalse(qa["errors"])
        self.assertNotIn(2, [x["cue"] for x in qa["issues"]])
        self.assertEqual(AV["reading_peaks"](cues,1)[0]["events"],[1,3,4])

    def test_syntax_error_is_local_but_blocks(self):
        self.sample("Before",r"{\t(1,2,\frz0}X",ART,r"{\p1}m 1 2 b 1 2","After")
        with self.assertRaises(ValueError):
            AV["read"](self.path)
        dest = self.root/"evidence"
        self.assertEqual(AV["main"](["scene",str(self.path),str(dest)]),1)
        r = json.loads((dest/"scene.json").read_bytes())
        self.assertEqual(r["invalid_lines"],[HEADER.count("\n")+2,HEADER.count("\n")+4])
        self.assertEqual((r["events"],r["vectors"],r["messages"]),(5,1,2))
        with self.assertRaises(FileExistsError):
            AV["scene_run"](self.path,dest,{})

    def test_drawing_change_is_detected(self):
        self.sample(ART,"Next")
        before = AV["read"](self.path)
        self.sample(ART.replace("100","101"),"Next")
        self.assertEqual(AV["audit"](AV["read"](self.path),"anime",source=before)["errors"],1)

    def test_repeated_dialogue_is_not_a_shadow(self):
        self.sample("Echo",ART,r"{\pos(24,33)}Echo","Echo")
        r,cues,_,_=AV["scene_read"](self.path,{"graphics":[COPY]})
        self.assertEqual((r["replicas"],r["messages"]),(2,2))
        self.assertEqual(AV["reading_peaks"](cues,1)[0]["events"],[1,4])
        self.assertEqual(AV["reading_peaks"](cues,1)[0]["cps"],4)
        for bad in [dict(COPY,main=2),dict(COPY,events=[1,1]),dict(COPY,reason="ok")]:
            with self.assertRaises(ValueError):
                AV["scene_read"](self.path,{"graphics":[bad]})
        self.sample("Echo",ART,"Other")
        with self.assertRaises(ValueError):
            AV["scene_read"](self.path,{"graphics":[COPY]})

    def test_roles_and_style_baseline(self):
        self.sample(r"{\fnGeorgia\move(1,2,3,4)\frz14}Olá")
        r,_,_,_=AV["scene_read"](self.path,dict(styles={"Default":dict(role="remote",expect={"fontsize":42})}))
        self.assertEqual(r["requested_fonts"],["Arial","Georgia"])
        self.assertEqual(r["effects"],{"move":1,"frz":1})
        self.assertEqual(set(r["warnings"]),{"channel:Default","model:Default:fontsize"})

    def test_overlapping_layers_and_low_contrast(self):
        base=bytes(480*270*3)
        target=bytes([22]*3)+base[3:]
        others=bytes([255]*3)+base[3:]
        shot=dict(safe=[2,2,480,270],protect=[[0,0,2,2]],surface=[1,1,10,10])
        d=AV["scene_pixels"]([base,others,target,others],shot,(480,270))
        self.assertEqual(set(d["flags"]),{"contrast","crop","protected","overlap","hidden","spill"})
        self.assertEqual(d["bounds"],[0,0,1,1])
        self.assertEqual(AV["scene_pixels"]([base]*4,{},(480,270))["flags"],["invisible"])

    def test_many_vectors_do_not_trigger_pair_renders(self):
        self.sample(ART,*([ART]*1000),"Read")
        cues=AV["read"](self.path)
        self.assertEqual(AV["audit"](cues,"anime",render=lambda *a:self.fail())["issues"],[])
        self.assertFalse(AV["reading_peaks"](cues,1))

    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg")
    def test_proof_binding_and_motion(self):
        import subprocess
        video=self.root/"color.mkv"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=s=640x360:r=25:d=2",
                        "-c:v","ffv1",video],check=True)
        self.sample(r"{\an5\move(180,100,460,100)}Café",r"{\pos(320,345)}Outra fala")
        dest=self.root/"proof"
        shots=[dict(events=[1],ms=t,track="pan",surface=[0,0,640,200],
                    faces=["NotARealFont"],choice="Keep above the lower caption.") for t in (100,900,1800)]
        plan=dict(styles={"Default":{"role":"dialogue"}},shots=shots)
        r=AV["scene_run"](self.path,dest,plan,video,Path("ffmpeg"))
        self.assertEqual(len(r["frames"]),3)
        self.assertLess(r["frames"][0]["bounds"][0],r["frames"][2]["bounds"][0])
        self.assertTrue("1:face:NotARealFont" in r["warnings"])
        self.assertNotIn("track:pan",r["warnings"])
        ref=dict(folder="proof",sha256=AV["digest"](dest/"scene.json"),
                 review="Compared all samples with original.",
                 decisions={w:"Inspected the synthetic font warning." for w in r["warnings"]})
        data=dict(scene=ref,source_sha256=r["video_sha256"],output_sha256=r["ass_sha256"])
        issues=[]
        AV["scene_evidence"](self.root,data,issues)
        self.assertFalse(issues)
        (dest/r["frames"][0]["folder"]/"phone.png").write_bytes(b"stale")
        AV["scene_evidence"](self.root,data,issues)
        self.assertEqual(issues,["scene_evidence"])
