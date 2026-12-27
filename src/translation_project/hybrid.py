"""Plan independent V4 readings and verify evidence against the exact delivery."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

ROLES = ("translator", "semantic_reviewer", "literary_reviewer")
CHECKS = (("meaning", "voice"), ("continuity", "rhythm"), ("ambiguity", "read_aloud"))


def require(ok, field):
    if not ok:
        raise ValueError("V4: " + field)


def _note(value, field):
    require(isinstance(value, str) and value.strip(), field)


def module(name):
    return runpy.run_path(str(Path(__file__).with_name(name + ".py")))


VERSIONS = ("v6", "v7", "v8", "v9", "v10", "v11", "v12", "v11plus")
EDIT_VERSIONS = ("v9", "v10", "v11", "v12", "v11plus")


def plan(settings):
    require(settings.get("review") == "hybrid" and settings.get("agents") == "parallel", "parallel")
    names = [settings.get(k) for k in ROLES]
    require(all(isinstance(n, str) and n.strip() for n in names)
            and len({n.strip().casefold() for n in names}) == 3, "three distinct agents")
    depth = ("focused", "standard", "strict").index(settings["review_intensity"]) + 1
    finish = ["consolidation", "technical", "final_review"]
    version = settings.get("post_edit")
    if version == "v11c":
        version = "v11plus"
    if version in VERSIONS:
        checks = ["semantic_recheck", "protected_terms", "ambiguity", "figurative_language", "cross_unit"]
        if settings["kind"] == "subtitles":
            checks += ["speakers", "screen_names"]
        if version in ("v7", "v8", "v9", "v10", "v11", "v12", "v11plus"):
            checks += ["oral_delivery", "register_voice", "term_flow"]
            if settings["kind"] == "subtitles":
                checks += ["compound_names", "syntax_breaks"]
        if version in ("v8", "v9", "v10", "v11", "v12", "v11plus"):
            checks += ["humor_timing", "address_equivalence", "title_meaning"]
            kind = settings["kind"]
            if kind == "subtitles":
                checks.append("timed_reading")
            elif kind in ("comic", "manga", "webtoon", "image", "illustrated"):
                checks.append("visual_sequence")
            elif kind in ("poetry", "play", "dialogue"):
                checks.append("performance_rhythm")
            elif kind in ("document", "essay", "custom"):
                checks.append("discourse_flow")
            else:
                checks.append("narrative_rhythm")
            checks.append("nuance_recheck")
        if version in EDIT_VERSIONS:
            if version in ("v10", "v11", "v12", "v11plus"):
                checks += ["sequence_reading", "quality_gain"]
            else:
                checks.append("minimal_edits")
            checks += ["emotional_force", "regression_check"]
            if settings["kind"] == "subtitles":
                checks.append("speaker_identity")
            if version in ("v11", "v11plus"):
                checks += ["action_agent", "action_completion", "term_specificity", "certainty"]
            if version == "v11plus":
                checks.append("narrative_recurrence")
            if version in ("v12", "v11plus"):
                priorities = {"timed_reading": "speaker_timing",
                              "visual_sequence": "balloon_economy",
                              "performance_rhythm": "spoken_cadence",
                              "discourse_flow": "argument_precision",
                              "narrative_rhythm": "narrative_voice"}
                priority = next(priorities[k] for k in checks if k in priorities)
                if settings["post_edit"] == "v11c":
                    checks = ["semantic_recheck", "implicit_limits", "cross_unit", priority, "context_reread"]
                else:
                    checks += ["risk_screen", priority, "context_reread"]
        finish[1:1] = checks
    return dict(intensity=settings["review_intensity"], isolated=True, freeze_before_reviews=True,
                tasks=[dict(role=k, agent=n, checks=[] if i == 0 else [pair[i-1] for pair in CHECKS[:depth]])
                       for i, (k, n) in enumerate(zip(ROLES, names))],
                finish=finish)


def effective(config, unit, volume=None):
    settings = config["settings"].copy()
    overrides = config.get("overrides", {})
    order = ("volume", "chapter", "page", "task")
    for key in sorted(overrides, key=lambda k: order.index(k.split("/", 1)[0])):
        override = overrides[key]
        scope, identifier = key.split("/", 1)
        target = volume if scope == "volume" else unit
        if target is not None and identifier == str(target):
            settings.update(override["settings"])
    if settings.get("review") != "hybrid":
        for name in (*ROLES, "review_intensity", "post_edit"):
            settings.pop(name, None)
    return settings


def fingerprint(data):
    require(data.strip(), "empty input")
    return sha256(data).hexdigest()


def template(data, settings, unit, source, draft, final=None):
    workflow = plan(settings)
    require(unit, "unit")
    identity = [data["obra"], data["versao"], str(unit), settings]
    frozen = dict(context=fingerprint(json.dumps(identity, sort_keys=True).encode()),
                  source=fingerprint(source), draft=fingerprint(draft))
    result = dict(frozen=frozen, translator=settings["translator"],
                readings={t["role"]: dict(agent=t["agent"], draft=frozen["draft"],
                                          findings=dict.fromkeys(t["checks"], ""))
                          for t in workflow["tasks"][1:]},
                final=fingerprint(final) if final is not None else None,
                consolidation="", technical="", final_review=False)
    version = settings.get("post_edit")
    if version == "v11c":
        version = "v11plus"
    if version in VERSIONS:
        result["post_edit"] = dict(final=result["final"], checks=dict.fromkeys(workflow["finish"][1:-2], ""),
                                   terms={}, speaker_exceptions={})
        if settings["post_edit"] == "v11c":
            result["post_edit"]["continuity"] = {}
        if settings["kind"] == "subtitles" and version != "v6":
            result["post_edit"]["break_exceptions"] = {}
        if version in EDIT_VERSIONS:
            result["post_edit"]["edits"] = {}
        if version == "v11plus":
            result["post_edit"]["recurrences"] = {}
        if version in ("v12", "v11plus"):
            result["post_edit"]["risks"] = {}
    return result


def _visible(raw):
    """Get searchable output without expanding arbitrary archives or embedded images."""
    import io
    import re
    import zipfile
    from html import unescape
    if raw.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            pages = [i for i in archive.infolist() if i.filename.endswith((".html", ".xhtml", "word/document.xml"))]
            require(sum(i.file_size for i in pages) <= 16000000, "document size")
            text = " ".join(archive.read(i).decode("utf-8-sig") for i in pages)
    else:
        text = raw.decode("utf-8-sig")
    if "[Events]" in text:
        text = " ".join(line.split(",", 9)[-1] for line in text.splitlines() if line.startswith("Dialogue:"))
        text = text.replace("\\N", " ")
    return " ".join(unescape(re.sub(r"<[^>]*>|\{\\[^}]*\}", "", text)).casefold().split())


def break_alerts(cues, language, terms=()):
    """Check visible lines within one cue. Never join turns or rewrite timing."""
    import re
    import unicodedata
    def norm(value):
        return " ".join(unicodedata.normalize("NFC", value).split())
    pt = language.lower().replace("_", "-").split("-")[0] == "pt"
    bound = set(("a o as os um uma uns umas de da do dos das em na no nas nos para pra pro "
                 "pelo pela pelos pelas ao aos à às com sem por entre sobre até sob que se "
                 "me te lhe lhes nos não nem mas ou e eu você ele ela nós eles elas vocês "
                 "vou vai vão vamos ia pode posso podia deve tem tinha tá tô está estão "
                 "estava foi ser ter").split())
    alerts = {}
    expressions = [norm(t).casefold().split() for t in terms if isinstance(t, str)]
    for index, cue in enumerate(cues, 1):
        lines = [norm(line) for line in cue.text.splitlines()]
        for pos, (left, right) in enumerate(zip(lines, lines[1:]), 1):
            if not left or not right:
                continue
            key = str(index) + "." + str(pos)
            a, b = left.casefold(), right.casefold()
            for words in expressions:
                for i in range(1, len(words)):
                    if (re.search(r"(?<!\w)" + re.escape(" ".join(words[:i])) + "$", a)
                            and re.match(re.escape(" ".join(words[i:])) + r"(?!\w)", b)):
                        alerts[key] = "protected_term"
            if key in alerts or re.match(r"^(?:[-–—]|\[)", right):
                continue
            last = left.split()[-1]
            if left.endswith("[") or re.fullmatch(r"\[[^]]+\]", last):
                alerts[key] = "speaker"
            elif re.match(r"^[,.;:!?%…)\]]", right) or left.endswith(("(", "“", "«")):
                alerts[key] = "punctuation"
            elif re.search(r"\d$", left) and re.match(r"^(?:kg|km|cm|ms|min|mm|m|s)\b", b):
                alerts[key] = "quantity"
            elif pt and last.casefold() in bound:
                alerts[key] = "syntax"
            elif last[0].isupper() and last[-1].isalpha() and (
                    right[0].isupper() or re.match(r"^(?:de|d[oa]s?) [A-ZÀ-Þ]", right)):
                alerts[key] = "name"
    return alerts


def _links(actual, field):
    links = actual.get(field)
    require(isinstance(links, dict), field)
    empty = "no_" + field
    if links:
        require(empty not in actual, "conflicting " + field + " evidence")
    else:
        _note(actual.get(empty), empty)
    return links.items()


def _post_edit(expected, report, raw):
    guard, actual = expected["post_edit"], report["post_edit"]
    require(raw and guard["final"] == actual["final"] == fingerprint(raw), "post_edit.final")
    for key in guard["checks"]:
        _note(actual["checks"][key], key)
    compact = "continuity" in guard
    if compact:
        for location, link in _links(actual, "continuity"):
            require(location.strip() and isinstance(link, dict), "continuity location")
            prior = link.get("prior_ref")
            require(isinstance(prior, str) and prior.strip() and prior.strip() != location.strip(),
                    "continuity prior_ref")
            require(link.get("decision") in ("preserve", "vary", "open"), "continuity decision")
            _note(link.get("reason"), "continuity reason")
    if "edits" in guard:
        edits = actual["edits"]
        require(isinstance(edits, dict), "edits")
        if not edits:
            _note(actual.get("unchanged"), "unchanged")
        for location, change in edits.items():
            require(location.strip() and isinstance(change, dict), "edit location")
            if compact or "quality_gain" in guard["checks"]:
                require(change.get("criterion") in ("meaning", "voice", "rhythm", "naturalness",
                        "emotion", "terms", "nuance", "technical"), "edit criterion")
                if compact or "action_agent" in guard["checks"]:
                    _note(change.get("source_check"), "edit source_check")
                reason = "gain"
            else:
                reason = "problem"
            for field in (reason, "before", "after", "recheck"):
                _note(change.get(field), "edit " + field)
            require(change["before"] != change["after"], "unchanged edit")
    if "recurrences" in guard:
        for location, link in _links(actual, "recurrences"):
            require(location.strip() and isinstance(link, dict), "recurrence location")
            refs = link.get("references")
            require(isinstance(refs, list) and len(refs) >= 2
                    and all(isinstance(ref, str) and ref.strip() for ref in refs)
                    and location.strip() in {ref.strip() for ref in refs}
                    and len({ref.strip() for ref in refs}) == len(refs), "recurrence references")
            require(link.get("decision") in ("preserve", "vary"), "recurrence decision")
            _note(link.get("reason"), "recurrence reason")
    if "risks" in guard:
        risks = actual.get("risks")
        require(isinstance(risks, dict), "risks")
        if risks and "recurrences" in guard:
            require("no_risks" not in actual, "conflicting risk evidence")
        if not risks:
            _note(actual.get("no_risks"), "no_risks")
        for location, risk in risks.items():
            require(location.strip() and isinstance(risk, dict), "risk location")
            kinds = risk.get("kinds")
            allowed = ("action_agent", "action_completion", "term_specificity", "certainty")
            if compact:
                allowed += ("implicit",)
            require(isinstance(kinds, list) and kinds and all(k in allowed for k in kinds)
                    and len(kinds) == len(set(kinds)), "risk kinds")
            if "implicit" in kinds:
                _note(risk.get("implicit_point"), "risk implicit_point")
                require(risk.get("decision") in ("open", "explicit"), "risk implicit decision")
            if compact and location in edits and "source_check" not in risk and "reread" not in risk:
                continue  # The edit already supplies source_check and recheck.
            for field in ("source_check", "reread"):
                _note(risk.get(field), "risk " + field)
        for location, change in edits.items():
            if change["criterion"] in ("meaning", "terms", "nuance"):
                require(location in risks, "risk missing " + location)
    exceptions = actual["speaker_exceptions"]
    require(isinstance(exceptions, dict) and set(exceptions) == set(guard["speaker_exceptions"]),
            "speaker_exceptions")
    for cue, reason in exceptions.items():
        _note(reason, "speaker " + cue)
    if "break_exceptions" in guard:
        reasons = actual["break_exceptions"]
        require(isinstance(reasons, dict) and set(reasons) == set(guard["break_exceptions"]),
                "break_exceptions")
        for key, note in reasons.items():
            _note(note, "line break " + key)
    terms = actual["terms"]
    require(isinstance(terms, dict), "terms")
    if not terms:
        _note(actual.get("no_terms"), "terms or no_terms")
        return
    body = _visible(raw)
    for term, count in terms.items():
        require(isinstance(term, str) and term.strip() and type(count) is int and count > 0, "term count")
        require(body.count(" ".join(term.casefold().split())) >= count, "missing term: " + term)


def verify(expected, report, final=None):
    for name in ("frozen", "translator", "final"):
        require(report[name] == expected[name], name)
    for role, reading in expected["readings"].items():
        row = report["readings"][role]
        for key in ("agent", "draft"):
            require(row[key] == reading[key], role + "." + key)
        for check in reading["findings"]:
            _note(row["findings"].get(check), role + "." + check)
    for key in ("technical", "consolidation"):
        _note(report[key], key)
    require(report["final_review"] is True, "final_review")
    if "post_edit" in expected:
        _post_edit(expected, report, final)


def registered(data, row, path, local):
    config = data.get("convencoes", {}).get("configuracao")
    if not config:
        return
    settings = effective(config, row["id"], row.get("volume"))
    if settings.get("review") != "hybrid":
        return
    source = local(row["fontes"]["original"]["arquivo"])
    draft = local(row["arquivo"] + ".draft")
    report = local(row["arquivo"] + ".hybrid.json")
    expected = template(data, settings, row["id"], source.read_bytes(), draft.read_bytes(), path.read_bytes())
    verify(expected, module("configure")["parse"](report.read_bytes()), path.read_bytes())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "source", "draft", "final", "evidence"):
        cli.add_argument("--" + name, type=Path, required=name in ("project", "source", "draft"))
    cli.add_argument("--manual", action="store_true")
    cli.add_argument("--unit", required=True)
    cli.add_argument("--volume")
    cli.add_argument("--profile", help="Audiovisual profile")
    args = cli.parse_args()
    try:
        cfg = module("configure")
        raw = cfg["read"](args.project / ("CONFIG.md" if args.manual else "projeto.json"))
        data = cfg["manual"](raw)[2] if args.manual else cfg["parse"](raw)
        config = data["convencoes"]["configuracao"]
        if any(k.startswith("volume/") for k in config["overrides"]):
            require(args.volume, "--volume")
        settings = effective(config, args.unit, args.volume)
        expected = template(data, settings, args.unit, args.source.read_bytes(), args.draft.read_bytes(),
                            args.final.read_bytes() if args.final else None)
        cues = None
        alerts = {}
        if args.final:
            fmt = args.final.suffix.lower().lstrip(".")
            require(fmt in settings["formats"], "formats")
            if fmt in ("srt", "ass", "vtt"):
                av = module("audiovisual")
                require(args.profile in av["PROFILES"], "--profile")
                reference = av["read"](args.source) if settings["timing"] == "preserve" else None
                cues = av["read"](args.final)
                result = av["audit"](cues, args.profile, source=reference)
                if settings.get("post_edit") in ("v9", "v10", "v11", "v12", "v11plus", "v11c"):
                    import re
                    for index, cue in enumerate(cues, 1):
                        require(not re.search(r"\[\s*[^\W\d_]\.?\s*\]", cue.text),
                                "ambiguous speaker initial " + str(index))
                guard = expected.get("post_edit", {})
                if "break_exceptions" in guard:
                    alerts = break_alerts(cues, settings["target_language"])
                    guard["break_exceptions"] = dict.fromkeys(alerts, "")
                require(result["events"] and not result["errors"], str(result["counts"]))
                if "post_edit" in expected:
                    expected["post_edit"]["speaker_exceptions"] = {
                        str(item["cue"]): "" for item in result["issues"] if item["code"] == "speaker"}
                    require(not any(result["counts"].get(k) for k in ("width", "lines", "cps", "combined_cps")),
                            "reading limits")
        if args.evidence:
            require(args.final, "--final")
            report = cfg["parse"](args.evidence.read_bytes())
            verify(expected, report, args.final.read_bytes())
            if cues and "break_exceptions" in expected.get("post_edit", {}):
                flags = break_alerts(cues, settings["target_language"], report["post_edit"]["terms"])
                split = [k for k, reason in flags.items() if reason == "protected_term"]
                require(not split, "split protected term: " + ", ".join(split))
        output = dict(verified=bool(args.evidence), evidence=expected)
        if alerts:
            output["break_alerts"] = alerts
        print(json.dumps(output, indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
