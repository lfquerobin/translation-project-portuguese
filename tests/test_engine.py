"""Isolated tests for the preference engine."""
import copy
import json
from pathlib import Path
import runpy
import unittest

resolve = runpy.run_path(str(Path(__file__).resolve().parents[1] / "src/translation_project/setup_preferences.py"))["resolve"]


def manga(**kw):
    req = {"profile": "manga", "answers": {"delivery": "localized", "formats": ["png", "cbz"],
                                           "source_language": "ja", "target_language": "pt-BR"}}
    req["answers"].update(kw)
    return req


class Preferences(unittest.TestCase):
    def test_bilingual(self):
        pt, en = (resolve({}, {}, lang) for lang in ("pt", "en"))
        self.assertNotIn("translator", pt["pending"])
        self.assertFalse(pt["conflicts"])
        self.assertEqual(pt["questions"][0]["key"], "kind")
        self.assertIn("obra", pt["questions"][0]["prompt"])
        self.assertIn("work", en["questions"][0]["prompt"])
        self.assertEqual(pt["settings"]["target_language"], "pt-BR")
        self.assertIn("target_language", en["pending"])
        self.assertFalse(any(q["key"] == "sfx" for q in pt["questions"]))
        self.assertTrue(all(q["required"] for q in en["questions"]))

    def test_profiles(self):
        for name in ("manga light_novel web_novel novel story poetry play essay illustrated document "
                     "subtitles comic webtoon image dialogue prose").split():
            with self.subTest(name=name):
                result = resolve({"profile": name}, {})
                self.assertEqual(result["kind"], name)
                self.assertEqual(result["settings"]["review"], "hybrid")
                self.assertEqual(result["settings"]["post_edit"], "v11plus")
                self.assertEqual("verse" in result["settings"], name == "poetry")
                self.assertEqual("timing" in result["settings"], name == "subtitles")
        custom = resolve({"kind": "poetry", "profile": "editorial"}, {})
        self.assertEqual(custom["settings"]["review"], "comparative")

    def test_questions(self):
        quick, guided, advanced = (resolve(dict(manga(), mode=level), {}) for level in ("quick","guided","advanced"))
        self.assertFalse(quick["questions"])
        self.assertLess(len(guided["questions"]), len(advanced["questions"]))
        self.assertTrue(any(q["key"] == "sfx" for q in guided["questions"]))
        self.assertTrue(any(q["key"] == "agents" for q in advanced["questions"]))
        self.assertFalse(any(q["key"] == "delivery" for q in advanced["questions"]))
        for mode, formats in (("original", ["html"]), ("text", ["md"])):
            values = resolve(dict(manga(delivery=mode, formats=formats), mode="advanced"), {})
            self.assertNotIn("sfx", values["settings"])
            self.assertNotIn("fonts", values["settings"])
            self.assertFalse(values["pending"])

    def test_inference_is_not_consent(self):
        req = {"description": "Páginas japonesas.\nPreciso ler no telefone.", "profile": "manga",
               "facts": {"source_language": "ja", "delivery": "localized", "formats": ["png"]}}
        result = resolve(req, {})
        self.assertEqual(result["origins"]["source_language"], "inferred")
        self.assertEqual(result["origins"]["reading_order"], "default")
        self.assertEqual(result["origins"]["kind"], "confirmed")
        self.assertIn("delivery", result["pending"])
        self.assertEqual(resolve(dict(req, confirm=["delivery","source_language"]), {})["pending"], ["formats"])
        self.assertFalse(resolve(dict(req, confirm=True), {})["pending"])
        empty = resolve({"description": "Não invente minha entrega", "confirm": True}, {})
        self.assertIn("delivery", empty["pending"])
        self.assertTrue(empty["warnings"])

    def test_priorities_and_scope(self):
        old = resolve(dict(manga(), confirm=True), {})
        project = {"schema": 2, "idioma_destino": "pt-BR", "convencoes": {
            "configuracao": old, "entrega": {"mode": "localized", "method": "local", "formats": ["png","cbz"]}}}
        snapshot = copy.deepcopy(project)
        req = {"scope":"chapter", "facts":{"formats":["pdf"]}, "answers":{"style":"literary"}}
        now = resolve(req, project)
        self.assertEqual(now["settings"]["formats"], ["png","cbz"])
        self.assertEqual(now["settings"]["style"], "literary")
        self.assertEqual(now["scope"], "chapter")
        self.assertTrue(now["warnings"])
        self.assertFalse(now["pending"])
        req["answers"].update(delivery="text", formats=["txt"])
        changed = resolve(req, project)
        self.assertNotIn("sfx", changed["settings"])
        self.assertFalse(changed["pending"])
        self.assertEqual(project, snapshot)
        self.assertTrue(resolve(manga(target_language="fr"), project)["conflicts"])

    def test_conflicts(self):
        for mode, formats in (("localized", ["html"]), ("original", ["pdf"]),
                              ("both", ["html"]), ("both", ["cbz"]), ("text", ["cbz"])):
            result = resolve(dict(manga(delivery=mode, formats=formats), confirm=True), {})
            self.assertIn("formats", result["pending"])
            self.assertTrue(result["conflicts"])
        self.assertFalse(resolve(manga(delivery="both",formats=["png","html"]), {})["pending"])
        self.assertTrue(resolve(manga(restoration="none", sfx="replace"), {})["conflicts"])
        self.assertFalse(resolve(manga(restoration="none", sfx="inline"), {})["conflicts"])

    def test_import(self):
        req = {"kind": "novel", "import": {"keys": ["names"], "settings": {
            "names":"adapt", "notes":"endnotes", "private":"do not import"}}}
        result = resolve(req, {})
        self.assertEqual(result["settings"]["names"], "adapt")
        self.assertEqual(result["origins"]["names"], "inferred")
        self.assertEqual(result["settings"]["notes"], "source")
        self.assertNotIn("private", json.dumps(result))
        req["answers"] = {"names":"established"}
        self.assertEqual(resolve(req, {})["settings"]["names"], "established")
        req["import"]["keys"] = ["missing"]
        with self.assertRaises(ValueError):
            resolve(req, {})

    def test_validation(self):
        for req in ({"scope":"global"}, {"answers":{"review":"off"}}, {"facts":{"unexpected":1}},
                    {"confirm":["missing"]}, {"mode":"auto"}, {"kind": "novel","profile":"manga"},
                    {"answers":{"formats":["cbz","cbz"]}}, {"answers":{"formats":[]}},
                    {"answers":{"formats":["gif"]}}, {"answers":{"naming_pattern":"../unsafe"}},
                    {"answers":{"source_language": True}}, {"answers":{"formats":"cbz"}},
                    {"answers":{"format":"cbz","formats":["cbz"]}}, {"profile":5}, {"answers":None}):
            with self.subTest(req=req), self.assertRaises(ValueError):
                resolve(req, {})

    def test_document_and_alias(self):
        req = {"profile":"document","answers":{"delivery":"document","format":"docx","source_language":"en"}}
        z = resolve(req, {})
        self.assertFalse(z["pending"])
        self.assertEqual(z["settings"]["formats"], ["docx"])
        self.assertNotIn("sfx", z["settings"])
        self.assertTrue(resolve({"profile":"subtitles", "answers":{"delivery":"document","format":"docx"}}, {})["conflicts"])

    def test_conditional_questions(self):
        z = resolve(dict(manga(naming="custom", fonts="supplied"),confirm=True), {})
        self.assertEqual(set(z["pending"]), {"naming_pattern","font_family"})
        self.assertTrue(all(q["required"] for q in z["questions"]))
        req = dict(manga(), facts={"agents":"parallel", "restoration":"manual"})
        self.assertEqual(set(resolve(req, {})["pending"]), {"agents","restoration"})

    def test_provenance_and_bilingual_summary(self):
        req = {"profile":"manga", "confirm":True, "facts":{"source_language":"ja"},
               "import":{"keys":["names"], "settings":{"names":"established"}},
               "answers":{"delivery":"original"}}
        for lang in ("pt", "en"):
            z = resolve(req, {"idioma_destino":"pt-BR"}, lang)
            self.assertFalse(z["pending"])
            self.assertEqual(set(z["origins"].values()), {"confirmed"})
            self.assertEqual(z["provenance"]["names"], "imported")
            self.assertEqual(z["provenance"]["formats"], "default")
            self.assertEqual(z["provenance"]["target_language"], "saved")
            self.assertEqual(z["provenance"]["source_language"], "inferred")
            self.assertEqual(z["provenance"]["delivery"], "explicit")
            self.assertNotIn("source_language", z["summary"])
            self.assertNotIn("=", z["summary"])
            self.assertIn("Idioma de partida" if lang=="pt" else "Source language", z["summary"])
        req.pop("confirm")
        self.assertFalse(any(q["key"]=="formats" for q in resolve(req, {})["questions"]))

if __name__ == "__main__":
    unittest.main()
