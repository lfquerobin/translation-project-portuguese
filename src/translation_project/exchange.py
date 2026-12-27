"""Intercâmbio em arquivo novo, sem gravar na memória do projeto."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
from xml.etree import ElementTree as ET

KINDS = ("xlf", "xliff", "po", "pot", "tmx", "tbx")
LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def tool(name):
    return runpy.run_path(str(Path(__file__).with_name(name + ".py")))


def need(ok, field):
    if not ok:
        raise ValueError(field)


def read(path):
    with path.open("rb") as stream:
        data = stream.read(16777217)
    need(len(data) <= 16777216, "16 MiB")
    return data


def unique(pairs):
    result = dict(pairs)
    need(len(pairs) == len(result), "JSON keys")
    return result


def conflicts(rows):
    seen = {}
    result = []
    for row in rows:
        value = row["target"]
        if not value:
            continue
        key = (row["source"].casefold(), row.get("context"), row.get("form"))
        first = seen.setdefault(key, row)
        if value != first["target"]:
            result.append([first["id"], row["id"]])
    return result


def parse(data, ext, src, dst):
    rows, writers, ids = [], [], set()

    def add(key, source, existing, locked, write, **meta):
        uid = json.dumps(key, ensure_ascii=False, separators=(",", ":"))
        need(len(rows) < 100000 and uid not in ids, "duplicate ID / limit: " + uid)
        ids.add(uid)
        rows.append(dict(id=uid, source=source, existing=existing, target=existing,
                         locked=locked, approved=False, **meta))
        writers.append(write)

    adapter = tool("exchange_po" if ext in ("po", "pot") else "exchange_xml")
    render = adapter["read"](data, ext, src, dst, add)
    need(rows, "segments")
    plan = dict(format=ext, sha256=sha256(data).hexdigest(), source_language=src,
                target_language=dst, segments=rows, conflicts=conflicts(rows))
    return plan, writers, render


def validate(expected, plan, approval):
    rows = plan.get("segments") if isinstance(plan, dict) else None
    need(isinstance(rows, list) and len(rows) == len(expected["segments"]), "segments")
    need(dict(plan, segments=[]) == dict(expected, segments=[]), "plan / SHA-256")
    pairs = []
    for a, b in zip(expected["segments"], rows):
        need(isinstance(b, dict) and dict(b, target=a["target"], approved=False) == a, a["id"])
        value = b["target"]
        need(isinstance(value, str) and type(b.get("approved")) is bool, a["id"])
        if a["locked"]:
            need(value == a["existing"], "locked " + a["id"])
        else:
            need(value.strip() and "\0" not in value, "target " + a["id"])
            pairs.append((a["source"], value))
            marks = r"⟦\d+⟧|%(?:\d+\$)?[-+0 #]*\d*(?:\.\d+)?[diuoxXfFeEgGcs]|%%|\{[^{}]*\}|</?[\w:.-]+(?:\s[^<>]*)?/?>"
            need(re.findall(marks, a["source"]) == re.findall(marks, value), "markers " + a["id"])
        if "fuzzy" in a.get("flags", []):
            need(b["approved"], "fuzzy " + a["id"])
        if "suggestion" in a and value != a["suggestion"]:
            need(b["approved"], "reference conflict " + a["id"])
        if approval:
            need(b["approved"] and value.strip() and "fuzzy" not in b.get("flags", []),
                 "approval " + a["id"])
    problems = conflicts(rows)
    need(not problems, "conflicts " + str(problems[:5]))
    if pairs:
        before, after = zip(*pairs)
        issues = tool("integrity")["inspect_pairs"](before, after, "." + expected["format"])
        need(not any(i["error"] for i in issues), "integrity " + str(issues[:3]))


def catalog(plan, fmt):
    src, dst = plan["source_language"], plan["target_language"]
    memory = fmt == "tmx"
    if memory:
        root = ET.Element("tmx", version="1.4")
        ET.SubElement(root, "header", creationtool="TranslationProject", creationtoolversion="1.14.0",
                      segtype="sentence", **{"o-tmf": "UTF-8"}, adminlang="en", srclang=src, datatype="plaintext")
        body = ET.SubElement(root, "body")
    else:
        root = ET.Element("tbx", type="TBX-Basic", style="dca",
                          xmlns="urn:iso:std:iso:30042:ed-2", **{LANG: src})
        desc = ET.SubElement(ET.SubElement(root, "tbxHeader"), "fileDesc")
        ET.SubElement(ET.SubElement(desc, "sourceDesc"), "p").text = plan["sha256"]
        body = ET.SubElement(ET.SubElement(root, "text"), "body")
    for n, row in enumerate(plan["segments"], 1):
        need(not row.get("codes") and not row.get("plural") and not row.get("context"),
             "plain pairs only: " + row["id"])
        unit = ET.SubElement(body, "tu", tuid=row["id"]) if memory else ET.SubElement(
            body, "conceptEntry", id="c" + str(n))
        for language, value in ((src, row["source"]), (dst, row["target"])):
            node = ET.SubElement(unit, "tuv" if memory else "langSec", {LANG: language})
            if not memory:
                node = ET.SubElement(node, "termSec")
            ET.SubElement(node, "seg" if memory else "term").text = value
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def extension(path):
    return path.suffix.lower().lstrip(".")


def check_pair(source, final, settings):
    src, dst = settings["source_language"], settings["target_language"]
    ext = extension(source)
    fmt = extension(final)
    need(fmt in settings["formats"] and fmt == ("po" if ext == "pot" else ext), "formats")
    original, writers, render = parse(read(source), ext, src, dst)
    data = read(final)
    target = parse(data, fmt, src, dst)[0]
    rows = []
    for a, b in zip(original["segments"], target["segments"], strict=True):
        need(a["id"] == b["id"] and a["source"] == b["source"], "ID / source")
        rows.append(dict(a, target=b["existing"], approved="fuzzy" in a.get("flags", [])))
    validate(original, dict(original, segments=rows), False)
    for row, put in zip(rows, writers):
        if not row["locked"]:
            put(row["target"])
    need(render() == data, "metadata / structure")


def _visible(raw):
    import io
    import zipfile
    from html import unescape
    if raw.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            if "xl/workbook.xml" in archive.namelist():
                plan = tool("documentos")["scan_local"](raw, ".xlsx")[0]
                return " ".join(" ".join(r["source"] for r in plan["segments"]).casefold().split())
            pages = [i for i in archive.infolist() if i.filename.endswith((".html", ".xhtml", "word/document.xml"))]
            need(sum(i.file_size for i in pages) <= 16000000, "document size")
            text = " ".join(archive.read(i).decode("utf-8-sig") for i in pages)
    else:
        text = raw.decode("utf-8-sig")
    if "[Events]" in text:
        text = " ".join(line.split(",", 9)[-1] for line in text.splitlines() if line.startswith("Dialogue:"))
        text = text.replace("\\N", " ")
    return " ".join(unescape(re.sub(r"<[^>]*>|\{\\[^}]*\}", "", text)).casefold().split())


def delivery(args, settings):
    if extension(args.final) in "idml fb2 tex latex adoc asciidoc ods odp rtf".split():
        if extension(args.final) != "rtf" or (settings["delivery"] == "document" and extension(args.source) == "rtf"):
            return tool("editorial_files")["delivery"](args, settings)
        return
    if extension(args.final) in "ssa ttml imsc dfxp fdx fountain".split():
        return tool("screen")["delivery"](args, settings)
    if settings["kind"] in ("game", "visual_novel") and extension(args.final) in tool("games")["FORMATS"]:
        tool("games")["delivery"](args, settings)
    elif extension(args.final) in KINDS:
        check_pair(args.source, args.final, settings)
    else:
        need(args.source.suffix.lower() == args.final.suffix.lower(), "source format")
        tool("documentos")["compare_local"](args.source, args.final, args.final.suffix.lower())


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--project", required=True, type=Path)
    cli.add_argument("--unit", required=True)
    cli.add_argument("--volume")
    cli.add_argument("--reference", type=Path, help="TMX or TBX for exact source matches only")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--apply", type=Path)
    group.add_argument("--compare", action="store_true")
    args = cli.parse_args(argv)
    try:
        cfg = tool("configure")["parse"](read(args.project / "projeto.json"))["convencoes"]["configuracao"]
        need(args.volume or not any(k.startswith("volume/") for k in cfg.get("overrides", {})), "--volume")
        settings = tool("hybrid")["effective"](cfg, args.unit, args.volume)
        ext, fmt = extension(args.source), extension(args.output)
        src, dst = settings["source_language"], settings["target_language"]
        need(ext in KINDS and src.lower() != dst.lower() and all(
            re.fullmatch(r"[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*", v) for v in (src, dst)), "format / language")
        need(settings["delivery"] == "document", "document")
        if args.compare:
            need(not args.reference, "--reference")
            check_pair(args.source, args.output, settings)
            print(json.dumps({"ok": True}))
            return 0
        expected, writers, render = parse(read(args.source), ext, src, dst)
        if args.reference:
            ref = extension(args.reference)
            need(ref in ("tmx", "tbx"), "--reference")
            reference = parse(read(args.reference), ref, src, dst)[0]
            need(not reference["conflicts"], "reference conflicts")
            expected["reference_sha256"] = reference["sha256"]
            matches = {r["source"]: r["target"] for r in reference["segments"]
                       if r["target"] and not r.get("codes")}
            for row in expected["segments"]:
                if not row.get("codes") and row["source"] in matches:
                    row["suggestion"] = matches[row["source"]]
        if not args.apply:
            need(fmt == "json", "plan.json")
            result = json.dumps(expected, ensure_ascii=False, indent=2).encode()
        else:
            need(fmt in settings["formats"] and (fmt in ("tmx", "tbx")
                 or fmt == ("po" if ext == "pot" else ext)), "formats")
            plan = json.loads(read(args.apply).decode("utf-8-sig"), object_pairs_hook=unique)
            validate(expected, plan, fmt in ("tmx", "tbx"))
            if fmt != ext and fmt in ("tmx", "tbx"):
                result = catalog(plan, fmt)
            else:
                for row, put in zip(plan["segments"], writers):
                    if not row["locked"]:
                        put(row["target"])
                result = render()
            reopened = parse(result, fmt, src, dst)[0]
            need([(r["source"], r["target"]) for r in reopened["segments"]] ==
                 [(r["source"], r["target"]) for r in plan["segments"]], "round trip")
        need(len(result) <= 16777216, "16 MiB")
        with args.output.open("xb") as stream:
            stream.write(result)
        print(json.dumps(dict(output=str(args.output), sha256=sha256(result).hexdigest(),
                              segments=len(expected["segments"]), input_conflicts=expected["conflicts"])))
        return 0
    except (KeyError, OSError, ValueError, TypeError, RuntimeError, AttributeError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
