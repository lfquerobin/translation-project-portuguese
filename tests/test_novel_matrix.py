"""Exercise all 111 alternatives on synthetic chapters from test_novel_text.

Use unittest discovery or execute the script with no arguments. Each language
resolves and composes the same fixtures. Only editorial effects count towards
uniqueness. The full output, including checks, must also agree across languages.

For a cross-installation audit, pass --pt and --en with the corresponding module
directories. --output saves an optional per-choice JSON comparison.
"""
import argparse
import unittest
import hashlib
import itertools
import json
from copy import deepcopy
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parent/"src/translation_project"
if not (LOCAL/"novel_catalog.py").exists():
    LOCAL = HERE
CAT = runpy.run_path(str(LOCAL/"novel_catalog.py"))
FIELDS, CUSTOM = CAT["CATALOG"], CAT["DETAILS"]
DEFAULTS = {k:v[2] for k,v in FIELDS.items()}
assert len(FIELDS)==31 and sum(len(v[-1]) for v in FIELDS.values())==111


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                    allow_nan=False).encode()).hexdigest()


def load(folder):
    resolve = runpy.run_path(str(folder / "setup_preferences.py"))["resolve"]
    compose = runpy.run_path(str(folder / "novel.py"))["compose"]
    return resolve,compose


def test_one(lang,key,letter,engine):
    resolve,compose = engine
    detail = {key:DETAILS[key]} if letter in CUSTOM.get(key, set()) else {}
    req = dict(profile="light_novel", review_profile="custom", answers=dict(source_language="ja",target_language="pt-BR",
               delivery="text", formats=["md"]), novel={key:letter}, details=detail, confirm=True)
    saved=deepcopy(req)
    result = resolve(req, {}, lang)
    assert req==saved, "request mutated"
    assert result["novel"] == {**DEFAULTS, key:letter}, "choice lost"
    assert result["details"].get(key) == detail.get(key), "detail lost"
    assert not result["pending"] and not result["conflicts"], (result["pending"],result["conflicts"])
    samples = fixture(key)
    outputs, complete = [], []
    for sample in samples:
        chapter=deepcopy(sample)
        target = compose(result,chapter)
        assert chapter==sample, "chapter mutated"
        outputs.append(observable(target,key))
        complete.append(digest(target))
    return outputs,complete


def field_diff(left,right):
    return sorted({name for a,b in zip(left,right,strict=True) for name in set(a) | set(b)
                   if a.get(name)!=b.get(name)})


def matrix(pt, en, strict=False):
    engines = {"pt":load(pt), "en":load(en)}
    report = {"questions":len(FIELDS), "implementations":list(engines),
              "scope":"Synthetic data, same fixture for all choices within each question.",
              "cases":[], "errors":[], "collisions":[], "differences":[]}
    report["compositions"] = 0
    for key,definition in FIELDS.items():
        records = {}
        for i in range(len(definition[-1])):
            letter = chr(65+i)
            paired,full = {},{}
            for lang, engine in engines.items():
                try:
                    paired[lang],full[lang]=test_one(lang,key,letter,engine)
                    report["compositions"] += len(paired[lang])
                except Exception as exc:
                    if strict:
                        raise
                    report["errors"].append(dict(key=key,choice=letter,lang=lang,
                                                type=type(exc).__name__,error=str(exc)))
            if len(full)==2 and full["pt"]!=full["en"]:
                report["differences"].append(dict(key=key,choice=letter,fields=["complete_output"]))
            records[letter]=paired
        for letter,pair in records.items():
            same = len(pair)==2 and pair["pt"]==pair["en"]
            if len(pair)==2 and not same:
                report["differences"].append(dict(key=key,choice=letter,fields=field_diff(pair["pt"],pair["en"])))
            item=dict(key=key, choice=letter, default=letter==DEFAULTS[key], equal=same,
                      hashes={lang:digest(out) for lang,out in pair.items()})
            baseline=records[DEFAULTS[key]].get("pt")
            if baseline and "pt" in pair:
                item["changed"]=field_diff(baseline,pair["pt"])
                item["evidence"]=evidence(pair["pt"],item["changed"])
            report["cases"].append(item)
        for a,b in itertools.combinations(records,2):
            identical=[lang for lang in engines if lang in records[a] and records[a][lang]==records[b].get(lang)]
            if identical:
                report["collisions"].append(dict(key=key, choices=[a,b], languages=identical))
    report["paired_count"]=sum(item["equal"] for item in report["cases"])
    report["executions"]=sum(len(item["hashes"]) for item in report["cases"])
    report["ok"]=report["paired_count"]==111 and not report["collisions"] and not report["differences"]
    return report


class TestNovelMatrix(unittest.TestCase):
    def test_distinct_editorial_effects_and_language_parity(self):
        report=matrix(LOCAL, LOCAL, strict=True)
        self.assertEqual(report["paired_count"],111)
        self.assertEqual(report["differences"],[])
        self.assertEqual(report["collisions"],[])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pt", type=Path, default=LOCAL)
    parser.add_argument("--en", type=Path, default=LOCAL)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--strict", action="store_true")
    args=parser.parse_args()
    report=matrix(args.pt,args.en,args.strict)
    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    print({k:v if k not in ("errors","cases") else len(v) for k,v in report.items()})
    print(report["errors"][:4])
    return int(not report["ok"])


def evidence(samples,changed):
    return [{k:(digest(value) if k=="markdown" else value)
             for k,value in row.items() if k in changed} for row in samples]


def fixture(key):
    # Paired runs vary exactly one menu answer. Multiple situations are needed
    # to distinguish conditional choices from always-on and always-off rules.
    c=chapter()
    c.update(order=4, unit="u4", version=3, date="2026-12-22", approved=True, reviewed=True,
             own_glossary={"雨":"chuva"}, glossary={"橋":"ponte"}, official={"駅":"estação"},
             terms=[{"source":"猫", "target":"gato"}],
             decisions=[dict(text="Nome de estação", relevant=True, exception=False),
                        dict(text="Pausa especial", relevant=True, exception=True),
                        dict(text="Quebra local", relevant=False, exception=False)],
             source="雨の駅", memory=[
                 dict(id="m1",order=1,selected=True), dict(id="m2",order=2,relevant=True),
                 dict(id="m3",order=3,relevant=True,authorized=True),
                 dict(id="m4",order=4,relevant=True,selected=True),dict(id="m5",order=5,relevant=True)])
    c["blocks"] = [b for b in c["blocks"] if b.get("kind")!="image"]
    c["illustrations"]=[
        dict(source="station.png",localized="station-pt.png",caption="Estação",mode="C",complex=False),
        dict(source="river.png",localized="river-pt.png",caption="Rio",mode="A",complex=True,approved=False)]
    for item in c["illustrations"]:
        c["blocks"].append(dict(kind="image", source=item["source"],alt=item["caption"]))
    c["blocks"].append(dict(text="O último trem partiu."))
    if key=="5.3":
        approved=deepcopy(c)
        approved["illustrations"][1]["approved"]=True
        simple=deepcopy(c)
        simple["illustrations"][1]["complex"]=False
        return [simple,c,approved]
    if key=="6.1":
        c["divergences"]=[dict(ja="傘",en="coat",relevant=True),dict(ja="本",en="book",relevant=False)]
    if key=="6.3":
        c["ambiguities"]=[dict(text="Quem voltou?",affects_meaning=True)]
    if key in ("7.1","7.2"):
        c["approved"]=False if key=="7.2" else True
        return [c,dict(c,end_volume=True),dict(c,important=True,complex=True)]
    if key=="7.4":
        c["questions"]=[dict(text="Grafia de apoio",significant=False),
                        dict(text="Nome da estação",significant=True,decision="Central",evidence="Placa")]
    return [c]


def observable(target,key):
    # No questionnaire labels, letters, summary strings, nominal policies or saved preferences.
    out={k:target[k] for k in ("markdown","filename","memory")}
    assert all(m["order"]<4 for m in out["memory"])
    assert "⟦" not in out["markdown"]
    out["gate"]=target["scope"]["advance"]
    if key>="5":
        selected=target["decisions"][key]
        for name,val in selected.items():
            if name in ("mode","policy","placement","sha256","advisory","primary","retrieved"):
                continue
            if name in ("images","interventions"):
                val=[{k:v for k,v in row.items() if k!="mode"} for row in val]
            out[name]=val
    return out


TEXT = runpy.run_path(str(HERE/"test_novel_text.py"))
chapter,DETAILS = TEXT["chapter"],TEXT["DETAILS"]
if __name__=="__main__":
    sys.exit(main())
