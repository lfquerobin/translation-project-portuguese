"""Preview, save and restore translation preferences independently of editorial approvals."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import runpy
import tempfile

LANG = "pt"
START, END = "<!-- translation-setup -->", "<!-- /translation-setup -->"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate field")
    return obj


def parse(raw):
    obj = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(obj, dict), "expected JSON object")
    return obj


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def read(path):
    require(not path.is_symlink(), f"symlink: {path.name}")
    return path.read_bytes() if path.exists() else None


def matches_draft(saved, digest, manual, request):
    # A fresh invocation may confirm the saved answers without --resume.
    try:
        draft = parse(saved)
    except (ValueError, UnicodeError):
        return False
    if (not isinstance(draft, dict) or draft.get("base") != digest
            or draft.get("manual") is not manual or draft.get("review_defaults") != 1
            or not isinstance(draft.get('request'), dict) or draft['request'].get('base', digest) != digest):
        return False
    def choices(data):
        return json.dumps({k: v for k, v in data.items() if k not in ("confirm", "base")}, sort_keys=True)
    return choices(draft["request"]) == choices(request)


def commit(changes):
    # Stage all writes before replacing either representation. Restore on failure.
    done = []
    stage = {}
    try:
        for path, (old, content) in changes.items():
            require(read(path) == old, f"modified: {path.name}")
            if content is None:
                continue
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                stage[path] = Path(f.name)
                f.write(content)
        for path, (old, content) in changes.items():
            require(read(path) == old, f"modified: {path.name}")
            if content is None:
                path.unlink()
            elif old is None:
                os.link(stage[path], path)
            else:
                os.replace(stage[path], path)
            done.append(path)
    except Exception:
        for path in reversed(done):
            old, new = changes[path]
            if read(path) == new:
                if old is None:
                    path.unlink()
                else:
                    path.write_bytes(old)
        raise
    finally:
        for tmp in stage.values():
            tmp.unlink(missing_ok=True)


def manual(raw):
    text = raw.decode("utf-8") if raw is not None else ""
    if raw is None:
        return "", "", {}
    require(text.count(START) == text.count(END) == 1, "unmanaged CONFIG.md")
    before, block = text.split(START)
    body, after = block.split(END)
    data = parse(body.split("\n```json\n", 1)[1].rsplit("\n```", 1)[0])
    return before, after, data


def impact(previous, settings):
    groups = {"management": "agents reports versioning approval", "export": "formats naming game_limit",
              "layout": "reading_order sfx scenario restoration lettering fonts layers resolution layout delivery",
              "edition": "target_language source_language kind units"}
    result = {}
    for key in sorted(set(previous) | set(settings)):
        if previous.get(key) != settings.get(key):
            group = next((k for k, fields in groups.items() if key in fields.split()), "editorial")
            if key.startswith("mg:"):
                section = key.split(":")[-1].split(".")[0]
                group = {"1":"editorial","2":"editorial","10":"review","12":"export"}.get(section,"layout")
            if key.startswith("ln:"):
                number = key.split(":")[-1]
                if number.startswith("5."):
                    group = "layout"
                elif number in ("4.3", "4.4"):
                    group = "export"
                elif number.startswith("7.") or number in ("8.2", "8.3"):
                    group = "management"
            result.setdefault(group, []).append(key)
    return result


def delivery(settings):
    mode = settings["delivery"]
    result = {"mode": mode, "formats": settings["formats"]}
    if mode in ("original", "localized", "both"):
        result["method"] = "local"
    return result


def project_sheet(path, settings, report=None):
    book = parse(path.read_bytes())
    d = delivery(settings)
    require(d.get("method") == "local" and book.get("pages"), "visual delivery required")
    require(all(c in ("png","cbz","epub","pdf","html","psd","ora","svg") for c in d["formats"]), "format")
    require(("html" in d["formats"]) == (d["mode"] != "localized") and
            any(f != "html" for f in d["formats"]) == (d["mode"] != "original"), "delivery")
    for ext in ("epub", "pdf"):
        if ext in d["formats"]:
            if settings.get("mg:12.1") in ("D","E"):
                book.setdefault(ext,True)
            require(book.get(ext), f"missing {ext} options")
        else:
            book.pop(ext, None)
    book["delivery"] = d
    book["lang"] = settings["target_language"]
    if "mg:profile" in settings:
        bridge = runpy.run_path(str(Path(__file__).with_name("manga_setup.py")))
        book, checks = bridge["compose"](book, settings)
        if report is not None:
            report.update(checks)
        else:
            require(not checks["blockers"], str(checks["blockers"][:3]))
    elif d["mode"] != "original":
        if settings.get("sfx") in ("replace", "inline"):
            book["inArt"] = True
        if settings.get("layers") in ("editable", "both"):
            book["layers"] = True
        elif settings.get("layers") == "flat":
            book.pop("layers", None)
            book.pop("layerDetail", None)
    if {"psd","ora","svg"}.intersection(d["formats"]):
        require(settings.get("layers") != "flat" and settings.get("mg:12.3") != "B", "layers")
        book["layers"] = True
    book["preferences"] = {k: settings[k] for k in (
        "uncertain_art","font_family","reading_order","sfx","scenario","restoration","lettering","fonts","resolution","layers") if k in settings}
    if settings.get("review") == "hybrid":
        book["review_plan"] = runpy.run_path(str(Path(__file__).with_name("hybrid.py")))["plan"](settings)
    else:
        book.pop("review_plan", None)
    return dump(book).encode()


def run(args):
    naming = runpy.run_path(str(Path(__file__).with_name("naming.py")))
    naming["prepare_path"](args, parse)
    require(not args.project.is_symlink(), "project symlink")
    root = args.project.resolve()
    register, view, draft = (root / f for f in ("projeto.json","CONFIG.md",".config-draft.json"))
    raw, md, saved = map(read, (register, view, draft))
    prefix, suffix, standalone = manual(md)
    legacy = None
    if args.manual and raw is not None:
        legacy = parse(raw)
        require(legacy.get("schema") == 1 and legacy.get("obra") and legacy.get("versao"),
                "manual sidecar requires a named legacy work")
        require(not standalone or all(standalone.get(k) == legacy[k] for k in ("obra","versao")),
                "manual sidecar belongs to another edition")
    if args.manual:
        require(not standalone or standalone.get("schema") == 2, "structured CONFIG.md")
    elif standalone:
        require(raw is not None and not standalone.get("schema"), "manual CONFIG.md requires --manual")
        previous_config = parse(raw).get("convencoes", {}).get("configuracao", {})
        require(all(previous_config.get(k) == v for k,v in standalone.items()), "modified CONFIG.md")
        require(previous_config.get("summary","") in md.decode("utf-8"), "modified CONFIG.md")
    data = standalone if args.manual else parse(raw) if raw is not None else {}
    if data:
        require(data.get("schema") == 2 and isinstance(data.get("unidades"), list), "v2 required")
    elif not args.manual and root.is_dir():
        require(not any(p.name != draft.name for p in root.iterdir()), "existing work: init --structured or --manual")
    if legacy:
        data.update(obra=legacy["obra"],versao=legacy["versao"])
        if legacy.get("idioma_destino") or legacy.get("idioma"):
            data["idioma_destino"] = legacy.get("idioma_destino") or legacy["idioma"]
    conventions = data.setdefault("convencoes", {})
    config = conventions.get("configuracao", {})
    require(not config or config.get("version") == 1, "unknown setup contract")
    current = config.get("revision", 0)
    digest = hashlib.sha256((raw or b"") + b"\x00" + (md or b"")).hexdigest()
    req = {}
    if args.resume:
        require(saved is not None, "missing draft")
        stored = parse(saved)
        require(stored.get("base") == digest and stored.get("manual") == args.manual, "outdated draft")
        req = stored["request"]
        if "review_defaults" not in stored:
            req.setdefault("review_profile", "custom")
    if args.request:
        incoming = parse(args.request.read_bytes())
        for key in ("answers","facts","novel","details","manga","manga_details"):
            if key in incoming:
                incoming[key] = {**req.get(key, {}), **incoming[key]}
        req.update(incoming)
    require(req.get("base", digest) == digest, "stale configuration")
    require(not (args.save_draft and saved is not None and not args.resume), "resume existing draft")
    require(not (args.rollback is not None and (args.request or args.resume or args.save_draft)), "rollback alone")
    history = config.get("history", [])
    rollback = None
    if args.rollback is not None:
        rollback = next((h for h in history if h["revision"] == args.rollback), None)
        require(rollback, "unknown revision")
        req = {"answers": rollback["settings"], "profile": rollback["profile"], "confirm": True}
    scope = req.get("scope", "project")
    unit = req.get("unit")
    if scope != "project":
        require(config and isinstance(unit, str) and unit.strip() and unit.isprintable() and len(unit)<=200, "scoped override requires existing setup and unit")
    elif unit is not None:
        raise ValueError("specify scope for unit")
    key = f"{scope}/{unit}"
    overrides = deepcopy(config.get("overrides", {}))
    source = deepcopy(data)
    if rollback:
        source["convencoes"].pop("configuracao", None)
        source["convencoes"].pop("entrega", None)
        overrides = rollback.get("overrides", {})
    elif key in overrides:
        effective = source["convencoes"]["configuracao"]
        for name in overrides[key]["settings"]:
            if name.startswith("mg:") and not name.startswith("mg:detail:"):
                detail = "mg:detail:"+name[3:]
                effective["settings"].pop(detail,None)
                effective["origins"].pop(detail,None)
        effective["settings"].update(overrides[key]["settings"])
        effective["origins"].update(overrides[key]["origins"])
        source["convencoes"]["entrega"] = delivery(effective["settings"])
    resolver = runpy.run_path(str(Path(__file__).with_name("setup_preferences.py")))["resolve"]
    naming["normalize_profile"](req)
    result = resolver({k:v for k,v in req.items() if k not in ("base","unit","work_type")}, source, LANG)
    for field, name in (("work","obra"),("edition","versao")):
        value = req.get(field) or data.get(name)
        if not isinstance(value, str) or not value.strip():
            result["pending"].append(field)
            result["questions"].append({"key":field, "required":True, "options":[],
                "prompt":({"work":"Qual é a obra?", "edition":"Qual é a edição?"} if LANG=="pt"
                          else {"work":"Which work?", "edition":"Which edition?"})[field]})
        else:
            require(not data.get(name) or data[name] == value, "different work or edition")
            data[name] = value
        result[field] = value
    settings = result["settings"]
    naming["identify"](data, req, result, settings, args)
    if settings.get("review") == "hybrid" and not result["pending"]:
        hybrid = runpy.run_path(str(Path(__file__).with_name("hybrid.py")))
        result["review_plan"] = hybrid["plan"](settings)
    previous = config.get("settings", {})
    result.update(base=digest, applied=False, revision=current, scope=scope, unit=unit,
                  impact=impact(source["convencoes"].get("configuracao", {}).get("settings", {}), settings))
    result["affected"] = [u.get("id") for u in data.get("unidades", [])
                          if set(result["impact"]) - {"management"} and
                          (scope == "project" or unit in (u.get("id"), u.get("volume")))]
    if result["affected"]:
        result["warnings"].append("Revalidar antes da entrega." if LANG=="pt" else "Recheck before delivery.")
    if rollback:
        result["impact"] = impact(previous,settings)
        if overrides != config.get("overrides",{}):
            result["impact"]["overrides"] = sorted(set(overrides) | set(config.get("overrides",{})))
        result["affected"] = [u["id"] for u in data.get("unidades",[]) if set(result["impact"]) - {"management"}]
    if args.save_draft:
        require(not args.sheet and not args.output, "draft cannot export")
        root.mkdir(parents=True, exist_ok=True)
        req.pop("confirm", None)
        commit({draft:(saved,dump(dict(base=digest, request=req, manual=args.manual, review_defaults=1)).encode())})
        result["draft"] = True
        return result
    require(bool(args.sheet) == bool(args.output), "--sheet and --output together")
    if args.sheet and not result["pending"] and not result["conflicts"]:
        require(args.output.parent.resolve() == args.sheet.parent.resolve(), "keep relative sheet paths")
        require(not args.output.exists() and not args.output.is_symlink() and args.output.resolve() not in (register,view,draft), "new output only")
        checks = {}
        projected = project_sheet(args.sheet, settings, checks)
        if checks:
            result["proof"] = checks
            if checks["blockers"]:
                result["conflicts"].append(dict(keys=["manga"], message=str(checks["blockers"][:3])))
        result["sheet_delivery"] = delivery(settings)
    if not args.apply:
        return result
    require(not result["pending"] and not result["conflicts"], "resolve questions and conflicts first")
    require(req.get("confirm") is True or (config and not args.request and not args.resume and args.sheet),
            "confirm:true required")
    target = settings["target_language"]
    if data.get("unidades") or scope != "project":
        require(data.get("idioma_destino") == target, "new edition required")
        require(not previous or previous["source_language"] == settings["source_language"], "new source edition required")
    changes = {}
    if args.sheet:
        changes[args.output] = (None, projected)
    if not args.request and not args.resume and args.sheet and rollback is None:
        commit(changes)
        result["exported"] = True
        return result
    if scope == "project":
        require(not previous or previous["kind"] == settings["kind"] or not overrides, "check scoped exceptions before changing work type")
        base = {k:result[k] for k in ("settings","origins","profile","summary")}
        base["provenance"] = result.get("provenance", result["origins"])
        if rollback:
            base["origins"] = rollback["origins"]
            base["provenance"] = rollback.get("provenance",rollback["origins"])
        conventions["entrega"] = {**conventions.get("entrega",{}), **delivery(settings)}
        if "method" not in delivery(settings):
            conventions["entrega"].pop("method",None)
        data.update(schema=2, idioma_destino=target)
        data.setdefault("unidades", [])
    else:
        base = {k: config[k] for k in ("settings","origins","profile","summary")}
        base["provenance"] = config.get("provenance", base["origins"])
        changed = {k:v for k,v in settings.items() if v != previous.get(k)}
        for name in list(changed):
            detail = "mg:detail:"+name[3:]
            if name.startswith("mg:") and detail in settings:
                changed[detail] = settings[detail]
        if settings.get("review") == "hybrid" and previous.get("review") != "hybrid":
            changed["agents"] = settings["agents"]
        if changed:
            overrides[key] = {"settings":changed, "origins":{k:result["origins"][k] for k in changed}}
        else:
            overrides.pop(key, None)
    base["overrides"] = overrides
    revision = current+1
    record = dict(**base, revision=revision, scope=scope, unit=unit, impact=result["impact"],
                  affected=result["affected"], at=datetime.now(timezone.utc).isoformat(), rollback=args.rollback)
    conventions["configuracao"] = dict(**base, version=1, revision=revision, history=history+[record])
    if not args.manual:
        changes[register] = (raw, dump(data).encode())
    title = "Configuração da obra" if LANG=="pt" else "Translation settings"
    projection = data
    block = (START+"\n# "+title+" · "+str(revision)+"\n\n"+data["obra"]+" · "+data["versao"]+
             "\n\n"+data["nome_projeto"]+
             "\n\n"+base["summary"]+"\n\n```json\n"+dump(projection if args.manual else
             {"settings":base["settings"],"origins":base["origins"],"overrides":overrides})+"```\n"+END)
    require(block.count(START)==block.count(END)==1 and block.count("```")==2, "reserved Markdown marker")
    changes[view] = (md,(prefix+block+(suffix if md else "\n")).encode())
    if args.resume or (saved is not None and args.request and matches_draft(saved, digest, args.manual, req)):
        changes[draft] = (saved,None)
    root.mkdir(parents=True, exist_ok=True)
    commit(changes)
    result.update(applied=True, revision=revision)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--project","--projeto",type=Path)
    target.add_argument("--parent","--pasta-base",type=Path)
    parser.add_argument("--request",type=Path)
    parser.add_argument("--manual",action="store_true")
    parser.add_argument("--resume",action="store_true")
    parser.add_argument("--rollback",type=int)
    parser.add_argument("--sheet",type=Path)
    parser.add_argument("--output",type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--save-draft",action="store_true")
    modes.add_argument("--apply","--aplicar",action="store_true")
    modes.add_argument("--dry-run",action="store_true")
    try:
        print(dump(run(parser.parse_args(argv))),end="")
    except (OSError,ValueError,TypeError,AttributeError,IndexError,KeyError) as e:
        parser.error(str(e))
    return 0


if __name__ == "__main__":
    import sys
    # Isolated Python ignores PYTHONUTF8 on redirected Windows streams.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    raise SystemExit(main())
