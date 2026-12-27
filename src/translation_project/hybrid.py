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


def module(name):
    return runpy.run_path(str(Path(__file__).with_name(name + ".py")))


def plan(settings):
    require(settings.get("review") == "hybrid" and settings.get("agents") == "parallel", "parallel")
    names = [settings.get(k) for k in ROLES]
    require(all(isinstance(n, str) and n.strip() for n in names)
            and len({n.strip().casefold() for n in names}) == 3, "three distinct agents")
    depth = ("focused", "standard", "strict").index(settings["review_intensity"]) + 1
    finish = ["consolidation", "technical", "final_review"]
    if settings.get("post_edit") == "v6":
        checks = ["semantic_recheck", "protected_terms", "ambiguity", "figurative_language", "cross_unit"]
        if settings["kind"] == "subtitles":
            checks += ["speakers", "screen_names"]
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
    if settings.get("post_edit") == "v6":
        result["post_edit"] = dict(final=result["final"], checks=dict.fromkeys(workflow["finish"][1:-2], ""),
                                   terms={}, speaker_exceptions={})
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


def _post_edit(expected, report, raw):
    guard, actual = expected["post_edit"], report["post_edit"]
    require(raw and guard["final"] == actual["final"] == fingerprint(raw), "post_edit.final")
    for key in guard["checks"]:
        note = actual["checks"][key]
        require(isinstance(note, str) and note.strip(), key)
    exceptions = actual["speaker_exceptions"]
    require(isinstance(exceptions, dict) and set(exceptions) == set(guard["speaker_exceptions"]),
            "speaker_exceptions")
    for cue, reason in exceptions.items():
        require(isinstance(reason, str) and reason.strip(), "speaker " + cue)
    terms = actual["terms"]
    require(isinstance(terms, dict), "terms")
    if not terms:
        reason = actual.get("no_terms")
        require(isinstance(reason, str) and reason.strip(), "terms or no_terms")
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
            note = row["findings"].get(check)
            require(isinstance(note, str) and note.strip(), role + "." + check)
    for key in ("technical", "consolidation"):
        require(isinstance(report[key], str) and report[key].strip(), key)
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
        if args.final:
            fmt = args.final.suffix.lower().lstrip(".")
            require(fmt in settings["formats"], "formats")
            if fmt in ("srt", "ass", "vtt"):
                av = module("audiovisual")
                require(args.profile in av["PROFILES"], "--profile")
                reference = av["read"](args.source) if settings["timing"] == "preserve" else None
                result = av["audit"](av["read"](args.final), args.profile, source=reference)
                require(result["events"] and not result["errors"], str(result["counts"]))
                if "post_edit" in expected:
                    expected["post_edit"]["speaker_exceptions"] = {
                        str(item["cue"]): "" for item in result["issues"] if item["code"] == "speaker"}
                    require(not any(result["counts"].get(k) for k in ("width", "lines", "cps", "combined_cps")),
                            "reading limits")
        if args.evidence:
            require(args.final, "--final")
            verify(expected, cfg["parse"](args.evidence.read_bytes()), args.final.read_bytes())
        print(json.dumps(dict(verified=bool(args.evidence), evidence=expected), indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
