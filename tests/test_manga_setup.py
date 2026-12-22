"""Exercise the complete bilingual path from selection to proof and replay."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).resolve().parents[1]
HERE = next(d for d in (ROOT/'src/translation_project', ROOT/'literary-translation/scripts')
            if (d/'manga_setup.py').is_file())
engine = runpy.run_path(str(HERE/'setup_preferences.py'))['resolve']
bridge = runpy.run_path(str(HERE/'manga_setup.py'))
cli = runpy.run_path(str(HERE/'manga.py'))
request = dict(profile="manga",manga_profile="balanced",confirm=True,
               answers=dict(source_language="ja",target_language="pt-BR",delivery="localized",formats=["cbz"]))
DETAIL = {"4.1":"Chalk","4.2":{"M":"Chalk"},"4.3":{"thought":"Chalk"},"4.5":{"min":12,"size":18},
          "4.6":{"padding":.1,"leading":1.1},"5.1":{"*":"inline"},"10.4":{"size":16,"lowContrast":.005}}


def saved(r):
    return {"convencoes":{"configuracao":{k:r[k] for k in ("profile","origins","settings")}}}


def matrix():
    outputs={}
    probes=[runpy.run_path(str(Path(__file__).with_name("test_manga_"+k+".py")))["observe"]
            for k in ("text","art","quality")]
    for k in bridge["CATALOG"]:
        results=outputs[k]={}
        for a,(code,pt,en) in bridge["options"](k).items():
            req=deepcopy(request)
            if k=="12.1" and a!="A":
                for name in ("delivery","formats"):
                    req["answers"].pop(name)
            if k=="7.1" and a=="A":
                req["manga"]={"5.1":"A"}
            req.setdefault("manga",{})[k]=a
            if code in ("custom","licensed","supplied"):
                req["manga_details"]={k:DETAIL[k]}
            result=engine(req,{},"en")
            assert pt and en and not result["pending"] and not result["conflicts"], (k,a,result["pending"],result["conflicts"])
            again=engine({},saved(result),"pt")
            assert again["settings"]==result["settings"] and again["manga"][k]==a, (k,a)
            probe=probes[(int(k.split(".")[0])-1)//4]
            results[a]=probe(k,again["manga"][k])
        assert len({json.dumps(o,sort_keys=True) for o in results.values()})==len(results),k
    return outputs


class MangaSetup(unittest.TestCase):
    def test_every_choice(self):
        result=matrix()
        self.assertEqual((len(result),sum(map(len,result.values()))),(60,208))

    def test_menu(self):
        presets=bridge["PRESETS"]
        self.assertEqual(len(presets),6)
        for preset in presets:
            q=deepcopy(request)
            if preset=="bilingual":
                q["answers"]={"source_language":"ja","target_language":"pt-BR"}
            r=engine(dict(q,manga_profile=preset),{})
            self.assertFalse(r["pending"] or r["conflicts"])
            self.assertEqual(r["manga"],bridge["defaults"](preset))
        count=lambda m:len(engine(dict(request,mode=m),{})["questions"])
        self.assertLess(count("quick"),count("guided"))
        self.assertLess(count("guided"),count("advanced"))
        self.assertNotIn("manga",engine({k:v for k,v in request.items() if k!="manga_profile"},{}))

    def test_import(self):
        src={"mg:detail:4.2":{"M":"Sans"},"mg:4.2":"C"}
        r=engine(dict(request,**{"import":{"settings":src,"keys":list(src)}}),{})
        self.assertEqual(r["manga_details"]["4.2"],{"M":"Sans"})
        r2=engine({"manga":{"4.2":"A"}},saved(r))
        self.assertNotIn("mg:detail:4.2",r2["settings"])

    def test_blocked(self):
        for combo in ({"5.1":"D","5.3":"B"},{"5.1":"A","5.2":"C"},{"7.1":"A","6.2":"B"}):
            self.assertTrue(engine(dict(request,manga=combo),{})["conflicts"])
        self.assertTrue(engine(dict(request,manga={"4.6":"D"}),{})["pending"])
        for answer in ({"9.9":"A"},{"1.1":"Z"}):
            with self.assertRaises(ValueError):
                engine(dict(request,manga=answer),{})

    def test_proof(self):
        req=dict(request,manga={"2.1":"B"})
        result=engine(req,{})
        sheet={"pages":[{"regions":[{"text":"Mei","box":[5,5,400,200],"masks":[[8,8,300,120]],"segments":["Mei",{"question":"2.1","variants":{"B":"-san"}}]}]}]}
        old=deepcopy(sheet)
        out,checks=bridge["compose"](sheet,result["settings"])
        self.assertFalse(checks["blockers"])
        self.assertEqual(sheet,old)
        self.assertEqual(out["pages"][0]["regions"][0]["text"],"Mei-san")
        self.assertEqual(cli["changed"](out,out),{})
        before=deepcopy(out)
        before["pages"][0]["regions"][0]["text"]="Mei"
        self.assertEqual(cli["changed"](before,out),{"1":[1]})
        sheet["pages"][0]["regions"][0]["approved"]=True
        self.assertTrue(bridge["compose"](sheet,result["settings"])[1]["blockers"])

    def test_original_and_strict(self):
        sheet={"pages":[{"regions":[dict(role="effect",text="BAM!",effect={
            "area":[0,0,50,50],"mode":"inline","reason":"Open area","parts":[{"text":"BAM!"}]})]}]}
        strict=engine(dict(request,manga={"5.1":"D"}),{})
        self.assertTrue(bridge["compose"](sheet,strict["settings"])[1]["blockers"])
        sheet["pages"][0]["regions"][0]["approved"]=True
        retain=engine(dict(request,manga={"5.1":"A"}),{})
        self.assertTrue(bridge["compose"](sheet,retain["settings"])[1]["blockers"])
        sheet["delivery"]={"mode":"original","formats":["html"],"method":"local"}
        html=engine(dict(request,answers={"source_language":"ja","target_language":"pt-BR"},
                         manga={"12.1":"F","4.2":"C"}),{})
        self.assertFalse(html["pending"] or html["conflicts"])
        self.assertEqual(bridge["compose"](sheet,html["settings"])[0],sheet)

    def test_scoped_draft_and_rollback(self):
        from argparse import Namespace
        from tempfile import TemporaryDirectory
        cfg=runpy.run_path(str(HERE/'configure.py'))
        with TemporaryDirectory() as directory:
            root=Path(directory)
            def step(req=None,**params):
                if req is not None:
                    (root/'request').write_text(json.dumps(req),encoding="utf-8")
                args=dict(project=root/'project',request=root/'request' if req is not None else None,
                          manual=False,resume=False,save_draft=False,apply=True,sheet=None,output=None,rollback=None)
                args.update(params)
                return cfg["run"](Namespace(**args))
            q=dict(request,work="K",edition="1",manga={"4.2":"C"},manga_details={"4.2":{"M":"Sans"}})
            step(q,save_draft=True,apply=False)
            a=step({"confirm":True},resume=True)
            step(dict(scope="page",unit="2",manga={"4.2":"A"},confirm=True))
            b=step(dict(scope="page",unit="2"),apply=False)
            self.assertEqual(b["manga_details"],{})
            self.assertEqual(b["manga"]["4.2"],"A")
            self.assertEqual(step(rollback=1)["settings"],a["settings"])

    def test_evidence_and_stale_text(self):
        from tempfile import TemporaryDirectory
        sheet={"pages":[{"regions":[{"text":"Olá!"}]}],"mangaProof":{"10.1":"pages"}}
        layout=[{"id":"0001","outsideRegions":0,"report":[{"index":1,"lines":[{"str":"OLÁ!"}]}]}]
        with TemporaryDirectory() as directory:
            path=Path(directory)/"layout.json"
            path.write_text(json.dumps(layout))
            def audit(evidence):
                return cli["inspect"](sheet,path,evidence,bridge["MODULES"][2])
            first=audit({})
            self.assertTrue(first["blockers"])
            evidence={"sha256":first["sha256"],"pages":["0001"]}
            self.assertFalse(audit(evidence)["blockers"])
            sheet["pages"][0]["regions"][0]["text"]="Oi!"
            self.assertTrue(audit(evidence)["blockers"])
