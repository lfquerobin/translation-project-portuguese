import json
from pathlib import Path
import runpy
import unittest

root = Path(__file__).resolve().parents[1]
mod = runpy.run_path(str(next(p for p in (
    root / 'src/translation_project/manga_quality.py',
    root / 'literary-translation/scripts/manga_quality.py',
    Path(__file__).with_name('quality.py')) if p.exists())))
catalog = mod["CATALOG"]
DETAILS = {"10.3":{"dir":"models"}, "10.4":{"size":18,"lowContrast":.005}}


def run(choices, regions, **extra):
    book = {"pages":[{"regions":regions}],**extra}
    report = {k:[] for k in ("blockers","warnings","tasks","review","changes")}
    values = {k:v[3][0][0] for k,v in catalog.items()}
    values.update(choices)
    mod["apply"](book,values,DETAILS,report)
    return book,report


def proof(size=16, density=.22, contrast=.01, residual=1):
    return [{"id":"0001","outsideRegions":0,"report":[
        {"index":1,"size":size,"optimization":{"metrics":{"density":density,"lowContrast":contrast}},
         "audit":{"clean":{"japanese":False},"residual":residual}}]}]


def memory(key, **overrides):
    r = {"source":"ドン","context":"hall","speaker":"K","memoryRefs":{key:"example"}}
    if key=="11.3":
        r["effect"] = {"area":[5,10,25,18]}
    entry = dict(work="W",order=1,approved=True,source=r["source"],context="hall",speaker="K",
                 font="Comic Neue",style={"oval":True},text="Bum!")
    entry.update(overrides)
    return r, dict(work="W",order=2,mangaMemory={key:{"example":entry}})


def observe(key,letter):
    choices = {key:catalog[key][3][ord(letter)-65][0]}
    if key.startswith("11."):
        r,extra = memory(key)
        book,report = run(choices,[r],**extra)
        _,native = run(choices,[],memory="previous.json")
        return [r,report["blockers"],native["blockers"]]
    if key=="9.5":
        return [run(choices,[],pages=[dict(spread="a",side=side,regions=[])])[1]["blockers"]
                for side in ("whole","right")]
    if key in ("9.4","10.1","10.2","10.3","10.4","12.2","12.4"):
        outcomes = []
        for layout, edge in [(proof(),1600),(proof(14,.32),2500)]:
            book,report = run(choices,[{"text":"Oi"}])
            e = {"sha256":mod["digest"](layout), "pages":["0001"], "comparisons":{"0001":"page.png"},
                 "outputs":{"0001":{"width":1100,"height":edge,"format":"png","bytes":50000}}}
            mod["inspect"](book,layout,e,report)
            outcomes.append([book.get("ocr"),report["blockers"],report["review"]])
        book,report = run(choices,[{}])
        mod["inspect"](book,proof(),{},report)
        outcomes.append(report["blockers"])
        return outcomes
    book,report = run(choices,[{"text":"Oi","box":[0,10,20,20],"unresolved":key=="10.5"},
                               {"box":[0,0,20,8],"text":"Oi!"}])
    return [book,report["blockers"],report["tasks"],report["review"]]


class Quality(unittest.TestCase):
    def test_observations(self):
        for key,row in catalog.items():
            with self.subTest(key=key):
                outcomes = {json.dumps(observe(key,chr(65+i)), sort_keys=True) for i in range(len(row[3]))}
                self.assertEqual(len(outcomes),len(row[3]))

    def test_scope(self):
        for key in ("11.1","11.2","11.3","11.4"):
            for changes in ({"work":"Other"},{"order":2},{"approved":False},{"context":"Elsewhere"}):
                r,extra = memory(key,**changes)
                old = dict(r)
                _,report = run({key:"reuse"},[r],**extra)
                self.assertTrue(report["blockers"])
                self.assertEqual(r,old)
            r,extra = memory(key)
            r["locked"] = True
            self.assertTrue(run({key:"reuse"},[r],**extra)[1]["blockers"])

    def test_complete_review(self):
        book,report = run({"9.4":"compact","10.1":"regions","10.2":"independent","10.3":"strict",
                           "10.4":"strict","12.2":"screen","12.4":"regions"},[{"text":"Oi"}])
        layout = proof(residual=0)
        e = {"sha256":mod["digest"](layout),"regions":["0001.1"], "translator":"T","reviewer":"R",
             "comparisons":{"0001.1":"proof.png"},
             "outputs":{"0001":{"width":1000,"height":1700,"format":"png","bytes":123456}}}
        mod["inspect"](book,layout,e,report)
        self.assertEqual(report["blockers"],[])
        mod["inspect"](book,proof(residual=0,size=17),e,report)
        self.assertIn("10–12 missing or stale evidence",report["blockers"])

    def test_fails_closed(self):
        for layout in (None,[],proof()):
            book,report = run({"10.1":"regions","10.2":"independent"},[{}])
            mod["inspect"](book,layout,None,report)
            self.assertTrue(report["blockers"])
        for mode in ("block","ask","review"):
            self.assertTrue(run({"10.5":mode},[{"unresolved":True}])[1]["blockers"])
        book,report = run({"9.1":"rtl","9.5":"split"},[],pages=[
            dict(spread="p",side=side,regions=[]) for side in ("right","left")])
        self.assertFalse(report["blockers"])
        self.assertTrue(book["rtl"])
        self.assertTrue(run({"9.2":"center"},[{"approved":True}])[1]["blockers"])
        self.assertTrue(run({"9.3":"manual"},[{"text":"Oi","lines":["Hello"]}])[1]["blockers"])

    def test_prefill(self):
        for key in ("11.1","11.3"):
            r,extra = memory(key)
            book = dict(pages=[dict(regions=[r])],**extra)
            report = dict(blockers=[],changes=[],review=[])
            mod["prefill"](book,{key:"reuse"},{},report)
            self.assertEqual(r["text"],"Bum!")
            r["text"] = "Outro"
            _,report = run({key:"reuse"},[r],**extra)
            self.assertTrue(report["blockers"])
            self.assertEqual(r["text"],"Outro")
