"""Behavioural probes for effects, inscriptions, restoration and protection."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(next(path for path in (
    ROOT / "src/translation_project/manga_art.py",
    ROOT / "literary-translation/scripts/manga_art.py",
    Path(__file__).with_name("art.py"),
) if path.is_file())))
CATALOG = MODULE["CATALOG"]
AREA = [12, 15, 120, 70]


def _effect(mode):
    data = {"area":AREA, "parts":[{"text":"PÁ", "frame":AREA, "angle":15,
            "curve":0.1, "perspective":0.1, "weight":500, "outline":2}]}
    if mode == "inline":
        data.update(mode="inline", reason="Free space")
    else:
        data.update(ink=[{"seeds":[[24,25]]}])
    return data


def _sound(mode="replace", **art):
    options = {k:_effect(k) for k in ("replace","inline")}
    return {"role":"effect","source":"バン","text":"PÁ","effect":_effect(mode),
            "art":dict(art, alternatives=options)}


def _box(**art):
    return {"role":"sign","box":AREA,"masks":[[25,25,20,20]],"text":"PÁ","source":"バン","art":art}


def _run(region, choices, details=None, **extra):
    book = dict(pages=[{"regions":[deepcopy(region)], "faceZones":[[1,1,3,5]],
                        "lineZones":[[4,5,4,7]]}], **extra)
    report = {k:[] for k in ("blockers","warnings","tasks","review","changes")}
    values = {k:rows[ord(choices.get(k,d))-65][0] for k,(_,_,d,rows) in CATALOG.items()}
    MODULE["apply"](book, values, details or {}, report)
    return book, report


def observe(key, letter):
    choices = {key:letter}
    samples = [_sound()]
    if key in ("5.1","5.2","6.1","6.2","6.3"):
        kind = {"6.1":"poster","6.2":"clothing","6.3":"decoration"}.get(key, "effect")
        samples = [_sound(mode, kind=kind, decision=decision) for mode,decision in
                   (("replace","preserve"),("inline","replace"))]
        if key.startswith("6"):
            for sample in samples:
                sample["art"].pop("decision")
    elif key == "5.3":
        samples = [dict(_box(), keep=True)]
    elif key == "5.7":
        samples = [_sound(complex=True, reviewed=True), _sound(complex=True, manual=True)]
    elif key == "6.4":
        samples = [_box(partial=True, visibleText="P")]
    elif key == "7.1":
        samples = [_box(manual=True), dict(_box(surface="lines"), restoration={"method":"lines"}), _box()]
    elif key == "7.2":
        samples = [_box(color=[125,125,125])]
    elif key == "7.3":
        samples = [_box(surface="tone", tile=[1,20,8,8])]
    elif key == "7.4":
        choices["7.1"] = "C"
        samples = [_box(surface="lines")]
    elif key == "7.5":
        samples = [_box(surface="texture")]
    elif key == "7.6":
        samples = [_box(generation=True)]
    elif key == "8.3":
        samples = [_box(tight=True), _box()]
    elif key == "8.4":
        samples = [_box(risk=True)]
    result = []
    for sample in samples:
        book, report = _run(sample, choices, {"5.1":{"1.1":"inline" if sample.get("effect", {}).get("mode") != "inline" else "replace"}})
        page = book["pages"][0]
        region = page["regions"][0] if page["regions"] else {}
        effect = region.get("effect", {})
        result.append({"retained":len(page.get("retainedArt",[])), "guard":page.get("protect",[]),
                       "text":region.get("text"), "mode":effect.get("mode","replace") if effect else None,
                       "parts":effect.get("parts"), "repair":region.get("restoration"),
                       "blocked":bool(report["blockers"]), "tasks":len(report["tasks"]),
                       "review":len(report["review"])})
    return result


class ArtTest(unittest.TestCase):
    def test_alternatives(self):
        self.assertEqual(len(CATALOG),21)
        for key, (_, _, _, rows) in CATALOG.items():
            with self.subTest(key=key):
                outcomes = {json.dumps(observe(key,chr(65+i)), sort_keys=True) for i in range(len(rows))}
                self.assertEqual(len(outcomes),len(rows))

    def test_strict(self):
        for letter in "ABC":
            region = _sound("inline")
            book, report = _run(region, {"5.1":letter}, inArt="replace")
            self.assertEqual(book["inArt"],"replace")
            self.assertTrue(report["blockers"])
            self.assertEqual(book["pages"][0]["regions"],[region])

    def test_guardrails(self):
        region = _sound("inline")
        region["art"].pop("alternatives")
        for sample, choices in ((region,{"5.1":"D"}), (_sound(),{"5.1":"E"}),
                                (_sound(),{"5.1":"F"}), (_box(),{"7.2":"B"}),
                                (_box(risk=True),{"7.2":"D"}), (_box(missing=True),{"8.3":"B"})):
            book, report = _run(sample, choices)
            self.assertTrue(report["blockers"])
            self.assertEqual(book["pages"][0]["regions"], [sample])

    def test_invalid_map(self):
        with self.assertRaises(ValueError):
            _run(_sound(),{"5.1":"F"},{"5.1":{"0.0":"replace"}})
        _, report = _run(_sound(),{"5.1":"F"},{"5.1":{"*":"replace","2.2":"replace"}})
        self.assertTrue(report["blockers"])

    def test_original(self):
        book, report = _run(_sound(), {"5.1":"A"}, delivery={"mode":"original"})
        self.assertEqual(book["pages"][0]["regions"], [_sound()])
        self.assertNotIn("inArt",book)
        self.assertFalse(any(report.values()))
