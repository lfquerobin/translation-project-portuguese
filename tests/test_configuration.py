"""Integration checks for the setup CLI, persisted views and rollback."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'src/translation_project' / 'configure.py'
REQUEST = dict(work="A ponte", edition="E1", profile="manga", confirm=True,
               answers=dict(source_language="ja", target_language="pt-BR",
                            delivery="localized", formats=["cbz"], sfx="replace"))


class SetupCLI(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dir = Path(directory.name)
        self.root = self.dir / "My work"
        self.path = self.root / "projeto.json"
        self.md = self.root / "CONFIG.md"

    def cli(self, request=None, *options, error=False):
        cmd = [sys.executable, "-I", "-B", "-S", str(SCRIPT), "--project",str(self.root),*options]
        if request is not None:
            file = self.dir / 'request.json'
            file.write_text(json.dumps(request),encoding="utf-8")
            cmd.extend(["--request",str(file)])
        p = subprocess.run(cmd,capture_output=True,encoding="utf-8")
        if error:
            self.assertNotEqual(p.returncode,0,p.stdout)
            return
        self.assertEqual(p.returncode,0,p.stderr)
        return json.loads(p.stdout)

    def register(self):
        return json.loads(self.path.read_bytes())

    def test_review_shortcuts(self):
        preview = self.cli(dict(REQUEST, mode="guided", confirm=False), "--save-draft")
        self.assertEqual(preview["review_menu"]["options"], ["balanced", "implicit", "custom"])
        self.assertEqual(preview["review_menu"]["suggestion"], "balanced")
        self.assertEqual(preview["settings"]["post_edit"], "v11plus")
        self.assertFalse(any(q["key"] == "post_edit" for q in preview["questions"]))
        result = self.cli({"confirm": True}, "--resume", "--apply")
        self.assertEqual(result["review_plan"], self.cli()["review_plan"])
        settings = result["settings"]
        self.assertEqual(len({settings[k] for k in ("translator", "semantic_reviewer", "literary_reviewer")}), 3)
        self.cli({"review_profile": "unknown"}, error=True)
        self.cli({"review_profile": "implicit", "answers": {"agents": "single"}}, error=True)
        updated = self.cli({"review_profile": "implicit", "confirm": True}, "--apply")
        self.assertEqual(updated["settings"]["post_edit"], "v11c")
        self.assertEqual(self.cli()["settings"], updated["settings"])

    def test_legacy_draft_and_manual_review(self):
        self.cli(REQUEST, "--save-draft")
        file = self.root / ".config-draft.json"
        old = json.loads(file.read_bytes())
        old.pop("review_defaults")
        file.write_text(json.dumps(old), encoding="utf8")
        saved = self.cli({"confirm": True}, "--resume", "--apply")
        self.assertEqual(saved["settings"]["review"], "final")
        self.assertNotIn("post_edit", self.cli()["settings"])
        custom = self.cli({"review_profile": "custom", "answers": {"review": "hybrid"}, "mode": "guided"})
        self.assertIn("v7", next(q for q in custom["questions"] if q["key"] == "post_edit")["options"])

    def test_preview_and_confirmation(self):
        self.assertFalse(self.cli(REQUEST)['applied'])
        self.cli(dict(REQUEST,confirm=False),"--apply",error=True)
        self.cli({"confirm":True},"--apply",error=True)
        self.assertFalse(self.root.exists())
        result=self.cli(REQUEST,"--apply")
        self.assertTrue(result['applied'])
        self.assertEqual(self.cli()["questions"],[])
        self.assertEqual(self.register()['convencoes']['entrega'],dict(mode="localized",method="local",formats=["cbz"]))
        self.assertIn("A ponte",self.md.read_text(encoding="utf-8"))

    def test_draft_and_recovery(self):
        self.cli(dict(REQUEST,answers={"source_language":"ja"}),"--save-draft")
        self.assertFalse(self.path.exists())
        self.assertIn("delivery",self.cli(None,"--resume")['pending'])
        self.cli({"confirm":True,"answers":dict(target_language="pt-BR",delivery="localized",formats=["png"])},
                 "--resume","--apply")
        self.assertFalse((self.root/".config-draft.json").exists())
        self.assertEqual(self.cli()['settings']['formats'],["png"])

    def test_direct_confirmation_cleans_only_matching_draft(self):
        draft = self.root / ".config-draft.json"
        self.cli(dict(REQUEST, confirm=False), "--save-draft")
        before = draft.read_bytes()
        self.cli(REQUEST, "--dry-run")
        self.cli(dict(REQUEST, confirm=False), "--apply", error=True)
        self.assertEqual(before, draft.read_bytes())
        self.cli(REQUEST, "--apply")
        self.assertFalse(draft.exists())
        self.cli({"answers":{"reports":"none"}}, "--save-draft")
        before = draft.read_bytes()
        self.cli(REQUEST, "--apply")
        self.assertEqual(before, draft.read_bytes())

    def test_stale(self):
        self.cli(REQUEST,"--apply")
        old=self.cli()['base']
        self.cli({"answers":{"reports":"none"}},"--save-draft")
        self.path.write_bytes(self.path.read_bytes()+b" ")
        self.cli({"confirm":True},"--resume","--apply",error=True)
        self.cli(dict(REQUEST,base=old),"--apply",error=True)

    def test_scope_and_rollback(self):
        self.cli(REQUEST,"--apply")
        local={"scope":"page","unit":"C03/P5"}
        self.cli(dict(local,answers={"formats":["png"]},confirm=True),"--apply")
        self.assertEqual(self.cli(local)["settings"]["formats"],["png"])
        self.assertEqual(self.cli()["settings"]["formats"],["cbz"])
        self.cli({"answers":{"style":"faithful"},"confirm":True},"--apply")
        self.assertEqual(self.cli()["settings"]["style"],"faithful")
        self.assertIn("style",self.cli(None,"--rollback","1")["impact"]["editorial"])
        self.cli(None,"--rollback","1","--apply")
        self.assertEqual(self.cli(local)["settings"]["formats"],["cbz"])
        self.assertEqual(len(self.register()['convencoes']['configuracao']['history']),4)
        self.cli(None,"--rollback","30","--apply",error=True)

    def test_manual_preserves_notes(self):
        self.cli(REQUEST,"--manual","--apply")
        self.assertFalse(self.path.exists())
        self.md.write_bytes(b"Personal notes\n"+self.md.read_bytes())
        self.cli({"confirm":True,"answers":{"reports":"none"}},"--manual","--apply")
        self.assertTrue(self.md.read_bytes().startswith(b"Personal notes"))
        self.assertEqual(self.cli(None,"--manual")['settings']['reports'],'none')
        self.cli(REQUEST,"--apply",error=True)

    def test_legacy(self):
        self.root.mkdir()
        old=dict(schema=2,obra="A ponte",versao="E1",idioma_destino="pt-BR",
                 unidades=[dict(id="C12",archive="unchanged")],custom={"voice":3},
                 convencoes={"local":True,"entrega":{"mode":"localized","formats":["cbz"]}})
        self.path.write_text(json.dumps(old),encoding="utf-8")
        self.cli({"profile":"manga","source_language":"ja","confirm":True},"--apply")
        for k in ("custom","unidades"):
            self.assertEqual(self.register()[k],old[k])
        self.assertEqual(self.cli({"answers":{"reports":"none"}})["affected"],[])
        self.assertEqual(self.cli({"answers":{"sfx":"inline"}})["affected"],["C12"])
        self.cli({"answers":{"target_language":"fr"},"confirm":True},"--apply",error=True)

    def test_other_registers(self):
        self.root.mkdir()
        self.path.write_bytes(b'{"schema":1}')
        self.cli(REQUEST,"--apply",error=True)
        self.assertEqual(self.path.read_bytes(),b'{"schema":1}')
        self.path.unlink()
        self.md.write_bytes(b"local configuration")
        self.cli(REQUEST,"--manual","--apply",error=True)
        self.assertEqual(self.md.read_bytes(),b"local configuration")

    def test_adapter_does_not_migrate(self):
        self.root.mkdir()
        raw=b'{"schema":1,"obra":"Book","versao":"E1","idioma":"pt-BR","custom":true}'
        self.path.write_bytes(raw)
        request=dict(REQUEST,work="Book")
        self.cli(request,"--apply",error=True)
        self.cli(request,"--manual","--apply")
        self.assertEqual(self.path.read_bytes(),raw)
        self.assertEqual(self.cli(None,"--manual")["settings"]["formats"],["cbz"])

    def test_manual_hybrid_manga(self):
        self.root.mkdir()
        legacy=b'{"schema":1,"obra":"Book","versao":"E1","idioma":"pt-BR","custom":true}'
        self.path.write_bytes(legacy)
        request=dict(REQUEST,work="Book",answers=dict(REQUEST["answers"],review="hybrid",
                     translator="T",semantic_reviewer="S",literary_reviewer="L"))
        setup=self.cli(request,"--manual","--apply")
        self.assertEqual(setup["review_plan"]["intensity"],"standard")
        sheet=self.dir/"page.json"
        sheet.write_bytes(b'{"pages":[{"image":"page.png"}]}')
        target=self.dir/"proof.json"
        saved=self.md.read_bytes()
        self.cli(None,"--manual","--sheet",str(sheet),"--output",str(target),"--apply")
        self.assertEqual(json.loads(target.read_bytes())["review_plan"],setup["review_plan"])
        self.assertEqual(self.path.read_bytes(),legacy)
        self.assertEqual(self.md.read_bytes(),saved)

    def test_v8_modalities(self):
        import runpy
        plan=runpy.run_path(str(SCRIPT.with_name('hybrid.py')))['plan']
        args=dict(review='hybrid',agents='parallel',translator='t',semantic_reviewer='s',
                  literary_reviewer='l',review_intensity='strict')
        for kind,step in [('manga','visual_sequence'),('web_novel','narrative_rhythm'),
                          ('subtitles','timed_reading'),('poetry','performance_rhythm'),
                          ('document','discourse_flow')]:
            before=plan(dict(args,kind=kind,post_edit='v7'))['finish']
            after=plan(dict(args,kind=kind,post_edit='v8'))['finish']
            self.assertEqual(after,before[:-2]+['humor_timing','address_equivalence',
                             'title_meaning',step,'nuance_recheck']+before[-2:])

    def test_v8_configuration(self):
        request=dict(REQUEST,answers=dict(source_language="ja",target_language="pt-BR",
                     review="hybrid",post_edit="v8",translator="T",semantic_reviewer="S",
                     literary_reviewer="L",delivery="text",formats=["txt"]),profile="web_novel")
        setup=self.cli(request,"--apply")
        self.assertEqual(setup["review_plan"],self.cli()["review_plan"])
        self.assertIn("nuance_recheck",setup["review_plan"]["finish"])

    def test_v7_boundaries(self):
        import runpy
        from types import SimpleNamespace
        detect=runpy.run_path(str(SCRIPT.with_name('hybrid.py')))['break_alerts']
        lines=['Chegou a\nchuva.', 'Olha o Rio\nde Janeiro!', 'O rei das\nsombras',
               '-[A] Para!\n-[B] Nunca!', 'Correu 20\nkm.', 'Vem comigo,\npor favor.',
               'Eu não\nquero.', 'Ele vai\nchegar.', 'Lá vem João\nSilva.']
        cues=[SimpleNamespace(text=x) for x in lines]
        flags=detect(cues,'pt-BR',['rei das sombras'])
        self.assertEqual(flags,{'1.1':'syntax','2.1':'name','3.1':'protected_term',
                                '5.1':'quantity','7.1':'syntax','8.1':'syntax','9.1':'name'})
        self.assertNotIn('1.1',detect(cues,'en'))

    def test_v10_delivery(self):
        self._quality_delivery("v10")

    def test_v11_delivery(self):
        self._quality_delivery("v11")

    def test_v11plus_delivery(self):
        self._quality_delivery("v11plus")

    def test_v11c_delivery(self):
        self._quality_delivery("v11c")

    def test_v12_delivery(self):
        self._quality_delivery("v12")

    def _quality_delivery(self, version):
        request=dict(REQUEST,profile="subtitles",answers=dict(source_language="en",target_language="pt-BR",
                    delivery="document",formats=["srt"],review="hybrid",post_edit=version,
                    translator="T",semantic_reviewer="S",literary_reviewer="L"))
        setup=self.cli(request,"--apply")
        plan=setup['review_plan']['finish']
        compact = version == "v11c"
        if compact:
            self.assertEqual(plan, ["consolidation", "semantic_recheck", "implicit_limits", "cross_unit",
                                    "speaker_timing", "context_reread", "technical", "final_review"])
        else:
            self.assertLess(plan.index('semantic_recheck'),plan.index('oral_delivery'))
            self.assertIn('register_voice',plan)
            self.assertIn('term_flow',plan)
            self.assertIn('quality_gain',plan)
            self.assertIn('sequence_reading',plan)
        self.assertNotIn('minimal_edits',plan)
        semantic = ("action_agent", "action_completion", "term_specificity", "certainty")
        for field in semantic:
            if version in ("v11", "v11plus"):
                self.assertGreater(plan.index(field), plan.index("regression_check"))
            else:
                self.assertNotIn(field, plan)
        self.assertEqual(setup['review_plan'],self.cli()['review_plan'])
        source,draft,final,record=[self.dir/n for n in ("en.srt","pt.draft","pt.srt","proof.json")]
        timing=b"1\n00:00:01,000 --> 00:00:04,000\n"
        source.write_bytes(timing+b"Look at the Black Sea!\n")
        draft.write_bytes(b"Mar Negro")
        cmd=[sys.executable,"-IBS",str(SCRIPT.with_name("hybrid.py")),"--project",str(self.root),
             "--unit","E1","--source",str(source),"--draft",str(draft),"--final",str(final),"--profile","anime"]
        def check(code,*opts):
            p=subprocess.run(cmd+list(opts),capture_output=True)
            self.assertEqual(p.returncode,code,p.stderr)
            if not code:
                return json.loads(p.stdout)
        for split in (True,False):
            final.write_bytes(timing+(b"Olha o Mar\nNegro!\n" if split else b"Olha o Mar Negro!\n"))
            preview=check(0)
            report=preview["evidence"]
            for row in report["readings"].values():
                row["findings"]=dict.fromkeys(row["findings"],"Place name")
            report.update(technical="timing",consolidation="Keep name",final_review=True)
            guard=report["post_edit"]
            guard["terms"]={"Mar Negro":1}
            guard["checks"]=dict.fromkeys(guard["checks"],"Place name checked")
            def attempt(code):
                record.write_text(json.dumps(report),encoding="utf8")
                check(code,"--evidence",str(record))
            guard["edits"]={"1":dict(criterion="rhythm",gain="Shorter pause",before="Mar Negro",after="Olha o Mar Negro!",recheck="Tone")}
            if compact:
                guard["edits"]["1"]["source_check"] = "Place name retained"
                guard["no_recurrences"] = "No repeated motif"
                guard["no_risks"] = "Only rhythm"
                if not split:
                    attempt(2)
                    guard["no_continuity"] = "No earlier material available"
                    attempt(0)
                    link = dict(prior_ref="Prologue §2", decision="preserve", reason="Same place")
                    guard["continuity"]["1"] = link
                    attempt(2)
                    del guard["no_continuity"]
                    attempt(0)
                    for field, invalid in (("prior_ref", " "), ("prior_ref", "1"),
                                           ("decision", "guess"), ("reason", "")):
                        value = link[field]
                        link[field] = invalid
                        attempt(2)
                        link[field] = value
                else:
                    guard["no_continuity"] = "No earlier material available"
                del guard["no_recurrences"]
                del guard["no_risks"]
            if version in ("v11plus", "v11c"):
                self.assertEqual("narrative_recurrence" in plan, not compact)
                guard["edits"]["1"]["source_check"] = "Place name retained"
                if not split:
                    guard["no_risks"] = "Only rhythm"
                    attempt(2)
                    guard["no_recurrences"] = "No earlier occurrence in the available scene"
                    attempt(0)
                    link = dict(references=["E1 title", "E1 cue 1"], decision="preserve",
                                reason="The place name echoes the title")
                    guard["recurrences"]["E1 cue 1"] = link
                    attempt(2)
                    del guard["no_recurrences"]
                    attempt(0)
                    link.update(decision="vary", reason="The spoken form abbreviates the full title")
                    attempt(0)
                    for field, invalid in (("references", ["E1 title", "E1 cue 2"]),
                                           ("references", ["E1 cue 1"]), ("references", ["E1 cue 1", " E1 cue 1 "]),
                                           ("references", ["a", " "]), ("decision", "edit"), ("reason", "")):
                        value = link[field]
                        link[field] = invalid
                        attempt(2)
                        link[field] = value
                    del guard["no_risks"]
            else:
                self.assertNotIn("recurrences", guard)
            if version in ("v12", "v11plus", "v11c"):
                if not compact:
                    self.assertEqual(plan[-5:-2], ["risk_screen", "speaker_timing", "context_reread"])
                if not split:
                    attempt(2)
                    guard["no_risks"] = "Only rhythm"
                    attempt(0)
                    for criterion in ("meaning", "terms", "nuance"):
                        guard["edits"]["1"]["criterion"] = criterion
                        attempt(2)
                    del guard["no_risks"]
                risk = dict(kinds=["term_specificity"], source_check="Black Sea",
                            reread="Proper name clear after the imperative")
                guard["risks"]["1"] = risk
                if not split:
                    attempt(0)
                    if compact:
                        brief = dict(kinds=["implicit"], implicit_point="Unnamed listener", decision="open")
                        guard["risks"]["1"] = brief
                        attempt(0)
                        for field in ("implicit_point", "decision"):
                            value = brief.pop(field)
                            attempt(2)
                            brief[field] = value
                        brief["decision"] = "guess"
                        attempt(2)
                        brief["decision"] = "explicit"
                        brief["reread"] = "Listener addressed"
                        attempt(2)
                        del brief["reread"]
                        guard["risks"] = {"2": brief}
                        attempt(2)
                        guard["risks"] = {"1": risk}
                    if version in ("v11plus", "v11c"):
                        guard["no_risks"] = "Only rhythm"
                        attempt(2)
                        del guard["no_risks"]
                    for field, invalid in (("reread"," "), ("source_check",None), ("kinds",[]),
                                           ("kinds",["voice"]), ("kinds",["certainty"]*2)):
                        value = risk[field]
                        risk[field] = invalid
                        attempt(2)
                        risk[field] = value
            if version in ("v11", "v11plus", "v11c"):
                guard["edits"]["1"].pop("source_check", None)
                if not split:
                    attempt(2)
                    for invalid in ("  ", False):
                        guard["edits"]["1"]["source_check"] = invalid
                        attempt(2)
                guard["edits"]["1"]["source_check"] = "Look at retains the imperative and place name"
            if split:
                self.assertEqual(preview['break_alerts'],{'1.1':'name'})
                attempt(2)
                guard['break_exceptions']['1.1']='False positive'
                attempt(2)
            else:
                attempt(0)
                guard["edits"]["1"]["criterion"]="preference"
                attempt(2)
                guard["edits"]["1"]["criterion"]="emotion"
                guard["edits"]["1"]["gain"]=""
                attempt(2)
                guard["edits"]={}
                attempt(2)
                guard["unchanged"]="Unchanged wording"
                attempt(0)
                if version in ("v11", "v11plus"):
                    for field in semantic:
                        note = guard["checks"].pop(field)
                        attempt(2)
                        guard["checks"][field] = note
                guard['checks']['implicit_limits' if compact else 'regression_check']=''
                attempt(2)

        final.write_bytes(timing+b"[M] Olha o Mar Negro!")
        check(2)

    def test_v9_delivery(self):
        request=dict(REQUEST,profile="subtitles",answers=dict(source_language="en",target_language="pt-BR",
                    delivery="document",formats=["srt"],review="hybrid",post_edit="v9",
                    translator="T",semantic_reviewer="S",literary_reviewer="L"))
        setup=self.cli(request,"--apply")
        plan=setup['review_plan']['finish']
        self.assertLess(plan.index('semantic_recheck'),plan.index('oral_delivery'))
        self.assertIn('register_voice',plan)
        self.assertIn('term_flow',plan)
        self.assertEqual(setup['review_plan'],self.cli()['review_plan'])
        source,draft,final,record=[self.dir/n for n in ("en.srt","pt.draft","pt.srt","proof.json")]
        timing=b"1\n00:00:01,000 --> 00:00:04,000\n"
        source.write_bytes(timing+b"Look at the Black Sea!\n")
        draft.write_bytes(b"Mar Negro")
        cmd=[sys.executable,"-IBS",str(SCRIPT.with_name("hybrid.py")),"--project",str(self.root),
             "--unit","E1","--source",str(source),"--draft",str(draft),"--final",str(final),"--profile","anime"]
        def check(code,*opts):
            p=subprocess.run(cmd+list(opts),capture_output=True)
            self.assertEqual(p.returncode,code,p.stderr)
            if not code:
                return json.loads(p.stdout)
        for split in (True,False):
            final.write_bytes(timing+(b"Olha o Mar\nNegro!\n" if split else b"Olha o Mar Negro!\n"))
            preview=check(0)
            report=preview["evidence"]
            for row in report["readings"].values():
                row["findings"]=dict.fromkeys(row["findings"],"Place name")
            report.update(technical="timing",consolidation="Keep name",final_review=True)
            guard=report["post_edit"]
            guard["terms"]={"Mar Negro":1}
            guard["checks"]=dict.fromkeys(guard["checks"],"Place name checked")
            def attempt(code):
                record.write_text(json.dumps(report),encoding="utf8")
                check(code,"--evidence",str(record))
            guard["edits"]={"1":dict(problem="Meaning",before="Mar Negro",after="Olha o Mar Negro!",recheck="Tone")}
            if split:
                self.assertEqual(preview['break_alerts'],{'1.1':'name'})
                attempt(2)
                guard['break_exceptions']['1.1']='False positive'
                attempt(2)
            else:
                attempt(0)
                guard["edits"]["1"]["problem"]=""
                attempt(2)
                guard["edits"]={}
                attempt(2)
                guard["unchanged"]="Unchanged wording"
                attempt(0)
                guard['checks']['regression_check']=''
                attempt(2)

        final.write_bytes(timing+b"[M] Olha o Mar Negro!")
        check(2)

    def test_v7_delivery(self):
        request=dict(REQUEST,profile="subtitles",answers=dict(source_language="en",target_language="pt-BR",
                    delivery="document",formats=["srt"],review="hybrid",post_edit="v7",
                    translator="T",semantic_reviewer="S",literary_reviewer="L"))
        setup=self.cli(request,"--apply")
        plan=setup['review_plan']['finish']
        self.assertLess(plan.index('semantic_recheck'),plan.index('oral_delivery'))
        self.assertIn('register_voice',plan)
        self.assertIn('term_flow',plan)
        self.assertEqual(setup['review_plan'],self.cli()['review_plan'])
        source,draft,final,record=[self.dir/n for n in ("en.srt","pt.draft","pt.srt","proof.json")]
        timing=b"1\n00:00:01,000 --> 00:00:04,000\n"
        source.write_bytes(timing+b"Look at the Black Sea!\n")
        draft.write_bytes(b"Mar Negro")
        cmd=[sys.executable,"-IBS",str(SCRIPT.with_name("hybrid.py")),"--project",str(self.root),
             "--unit","E1","--source",str(source),"--draft",str(draft),"--final",str(final),"--profile","anime"]
        def check(code,*opts):
            p=subprocess.run(cmd+list(opts),capture_output=True)
            self.assertEqual(p.returncode,code,p.stderr)
            if not code:
                return json.loads(p.stdout)
        for split in (True,False):
            final.write_bytes(timing+(b"Olha o Mar\nNegro!\n" if split else b"Olha o Mar Negro!\n"))
            preview=check(0)
            report=preview["evidence"]
            for row in report["readings"].values():
                row["findings"]=dict.fromkeys(row["findings"],"Place name")
            report.update(technical="timing",consolidation="Keep name",final_review=True)
            guard=report["post_edit"]
            guard["terms"]={"Mar Negro":1}
            guard["checks"]=dict.fromkeys(guard["checks"],"Place name checked")
            def attempt(code):
                record.write_text(json.dumps(report),encoding="utf8")
                check(code,"--evidence",str(record))
            if split:
                self.assertEqual(preview['break_alerts'],{'1.1':'name'})
                attempt(2)
                guard['break_exceptions']['1.1']='False positive'
                attempt(2)
            else:
                attempt(0)
                guard['checks']['oral_delivery']=''
                attempt(2)

    def test_hybrid_subtitle_delivery(self):
        request=dict(REQUEST,profile="subtitles",answers=dict(source_language="en",target_language="pt-BR",
                    delivery="document",formats=["srt"],review="hybrid",review_intensity="focused",
                    translator="T",semantic_reviewer="S",literary_reviewer="L"))
        self.cli(request,"--apply")
        source,draft,final,record=[self.dir/n for n in ("en.srt","pt.draft","pt.srt","proof.json")]
        timing=b"1\n00:00:01,000 --> 00:00:03,000\n"
        source.write_bytes(timing+b"Come here!\n")
        draft.write_bytes(timing+"Venha aqui!\n".encode())
        final.write_bytes(timing+"Vem cá!\n".encode())
        cmd=[sys.executable,"-IBS",str(SCRIPT.with_name("hybrid.py")),"--project",str(self.root),
             "--unit","E1","--source",str(source),"--draft",str(draft),"--final",str(final),"--profile","anime"]
        def check(code):
            p=subprocess.run(cmd,capture_output=True)
            self.assertEqual(p.returncode,code,p.stderr)
            if not code:
                return json.loads(p.stdout)
        report=check(0)["evidence"]
        for row in report["readings"].values():
            self.assertEqual(len(row["findings"]),1)
            for key in row["findings"]:
                row["findings"][key]="Informal invitation"
        report.update(technical="Timing checked",consolidation="Shorter invitation",final_review=True)
        record.write_text(json.dumps(report),encoding="utf8")
        cmd.extend(["--evidence",str(record)])
        self.assertTrue(check(0)["verified"])
        report["readings"]["semantic_reviewer"]["agent"]="L"
        record.write_text(json.dumps(report),encoding="utf8")
        check(2)
        del cmd[-2:]
        final.write_bytes(final.read_bytes().replace(b"03,000",b"04,000"))
        check(2)

    def test_sheet(self):
        source=self.dir/"original.json"
        target=self.dir/"new.json"
        source.write_bytes(b'{"pages":[{"image":"page.png"}]}')
        options=("--apply","--sheet",str(source),"--output",str(target))
        self.cli(REQUEST,*options)
        sheet=json.loads(target.read_bytes())
        self.assertTrue(sheet["inArt"])
        self.assertEqual(sheet["delivery"]["formats"],["cbz"])
        self.assertEqual(sheet["pages"],json.loads(source.read_bytes())["pages"])
        previous=self.path.read_bytes()
        self.cli(REQUEST,*options,error=True)
        self.assertEqual(self.path.read_bytes(),previous)

    def test_protected_derived_view(self):
        self.cli(REQUEST,"--apply")
        self.md.write_bytes(self.md.read_bytes().replace(b'"cbz"',b'"png"'))
        self.cli(REQUEST,"--apply",error=True)

    def test_entrypoint(self):
        if SCRIPT.parent.name=="scripts":
            cmd=[str(SCRIPT.parent/"project.py"),"configure"]
        else:
            cmd=["-m","src.translation_project","configurar"]
        p=subprocess.run([sys.executable,"-B",*cmd,"--project",str(self.root)],cwd=ROOT,capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn("kind",json.loads(p.stdout)["pending"])


if __name__=="__main__":
    unittest.main()
