"""Traduza uma cópia editorial sem executar o conteúdo ou abrir referências."""
import argparse
from hashlib import sha256
import html
from io import BytesIO
import json
from pathlib import Path
import re
import runpy
import zipfile
import zlib
from xml.parsers import expat
from xml.etree import ElementTree as ET

MIME = {"idml": "application/vnd.adobe.indesign-idml-package",
        "ods": "application/vnd.oasis.opendocument.spreadsheet",
        "odp": "application/vnd.oasis.opendocument.presentation"}
PLAIN = {"tex", "latex", "rtf", "asciidoc", "adoc"}
OD = "urn:oasis:names:tc:opendocument:xmlns:"
OFFICE = OD+"office:1.0|"
TABLE = OD+"table:1.0|"
TEXT = OD+"text:1.0|"
FB = "http://www.gribuser.ru/xml/fictionbook/2.0|"
ID = "http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging"
LIMIT = 16 << 20


def tool(name):
    return runpy.run_path(str(Path(__file__).with_name(name+".py")))


def need(ok, field):
    if not ok:
        raise ValueError(field)


def load(path):
    with path.open("rb") as f:
        raw = f.read(LIMIT+1)
    need(len(raw) <= LIMIT, "16 MiB")
    return raw


def xml_bytes(raw):
    raw.decode("utf-8-sig")
    need(b"\0" not in raw and not re.search(
        br"""<!DOCTYPE|<!ENTITY|<!\[CDATA\[|<\?xml\b[^>]*encoding\s*=\s*["'](?!utf-8["'])""", raw, re.I),
        "UTF-8 XML without DTD, CDATA or entities")
    return raw


def package(raw, fmt):
    """Inspect packages in memory. Never extract paths or resolve references."""
    with zipfile.ZipFile(BytesIO(raw)) as z:
        entries = z.infolist()
        need(0 < len(entries) <= 2048 and sum(i.file_size for i in entries) <= 64 << 20, "ZIP limits")
        names = set()
        files = {}
        for i in entries:
            path = i.filename
            key = path.casefold()
            need(path == i.orig_filename and key not in names and not set(path).intersection("\\:") and
                 all(part not in ("", ".", "..") for part in path.rstrip("/").split("/")) and
                 (i.external_attr >> 28) != 10 and not i.flag_bits & 1 and
                 i.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED), "ZIP entry "+path)
            need(not key.startswith(("basic/", "scripts/")) and "signatures" not in key, "scripts / signature")
            names.add(key)
            files[path] = z.read(i)
        comment = z.comment
    need(entries[0].filename == "mimetype" and entries[0].compress_type == 0 and
         files["mimetype"] == MIME[fmt].encode(), "mimetype")
    if fmt == "idml":
        root = ET.fromstring(xml_bytes(files["designmap.xml"]))
        need(root.tag == "Document", "IDML designmap")
        parts = [n.attrib["src"] for n in root.iter("{"+ID+"}Story")]
        need(parts and len(parts) == len(set(parts)) and
             all(re.fullmatch(r"Stories/[^/]+\.xml", p) for p in parts), "IDML stories")
        need(set(parts) == {p for p in files if re.fullmatch(r"Stories/[^/]+\.xml", p)}, "unmapped story")
    else:
        manifest = ET.fromstring(xml_bytes(files["META-INF/manifest.xml"]))
        need(manifest.tag.endswith("}manifest") and not any(e.tag.endswith("}encryption-data")
             for e in manifest.iter()), "manifest / encryption")
        parts = ["content.xml"]
    need(all(p in files for p in parts), "missing content")
    return files, entries, comment, parts


def xml_runs(raw, fmt, add, edit, language):
    parser = expat.ParserCreate(namespace_separator="|")
    stack, chunks = [], []
    start = None
    root_seen = False
    seen_body = False
    names = []
    cell = False
    role = ""
    block = 0

    def flush():
        nonlocal start
        if start is not None:
            value = "".join(chunks)
            end = parser.CurrentByteIndex
            if role == "language":
                if value.strip():
                    edit(start, end, language.encode())
            elif value.strip():
                add(start, end, value, role+"#"+str(block))
            chunks.clear()
            start = None

    def push(tag, attrs):
        nonlocal root_seen, seen_body, cell, role, block
        flush()
        need(len(stack)<256, "XML depth")
        if not stack:
            root = {"fb2": FB+"FictionBook", "idml": ID+"|Story"}.get(fmt, OFFICE+"document-content")
            need(tag == root, "XML root")
            root_seen = True
        stack.append((cell, role))
        names.append(tag)
        if fmt == "fb2":
            if tag == FB+"body":
                seen_body = True
            if tag == FB+"lang" and names[-2:] == [FB+"title-info", FB+"lang"]:
                role = "language"
            elif tag == FB+"a" and attrs.get("type") == "note":
                role = ""
            elif tag == FB+"book-title" and FB+"title-info" in names:
                role = "title"
            elif (FB+"body" in names or FB+"annotation" in names) and tag in {
                    FB+n for n in ("p", "v", "subtitle", "text-author", "th", "td", "date")}:
                role = "title" if FB+"title" in names else tag.split("|")[-1]
                block += 1
            elif tag in (FB+"code", FB+"image", FB+"binary") or not tag.startswith(FB):
                role = ""
        elif fmt == "idml":
            role = ""
            if tag == "Story":
                seen_body = True
            if tag == "ParagraphStyleRange":
                block += 1
            if tag == "Content" and "Story" in names and "CharacterStyleRange" in names and not any(
                    n in names for n in ("Properties", "TextVariableInstance", "CrossReferenceSource", "Note")):
                role = "story"
        else:
            body = OFFICE+("spreadsheet" if fmt == "ods" else "presentation")
            if tag == body and OFFICE+"body" in names:
                seen_body = True
            need(tag != OFFICE+"scripts", "ODF scripts")
            if tag == TABLE+"table-cell":
                cell = (TABLE+"formula" not in attrs and attrs.get(OFFICE+"value-type","string") == "string")
                need(not cell or OFFICE+"string-value" not in attrs, "duplicate cell string")
            if tag in (TEXT+"p", TEXT+"h"):
                block += 1
                role = ""
                if body in names and (fmt == "odp" or cell) and OFFICE+"annotation" not in names:
                    role = "cell" if fmt == "ods" else "slide"
            elif tag not in (TEXT+"span", TEXT+"a"):
                role = ""

    def chars(value):
        nonlocal start
        if role:
            if start is None:
                start = parser.CurrentByteIndex
            chunks.append(value)

    def pop(tag):
        nonlocal cell, role
        flush()
        names.pop()
        cell, role = stack.pop()

    parser.StartElementHandler = push
    parser.EndElementHandler = pop
    parser.CharacterDataHandler = chars
    parser.CommentHandler = lambda *_: flush()
    parser.ProcessingInstructionHandler = lambda *_: flush()
    parser.Parse(xml_bytes(raw), True)
    need(root_seen and seen_body, "missing document body")


def scan(raw, fmt, settings, unit, volume):
    need(fmt in PLAIN or fmt in MIME or fmt == "fb2", "format")
    need(settings["delivery"] == "document" and fmt in settings["formats"], "document / formats")
    plan = dict(format=fmt, unit=unit, volume=volume, sha256=sha256(raw).hexdigest(), segments=[],
                **{k: settings[k] for k in ("kind", "source_language", "target_language")})
    lang = plan["target_language"]
    need(re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", lang), "language")
    if fmt in MIME:
        files, entries, comment, parts = package(raw, fmt)
    else:
        files, entries, comment, parts = {fmt: raw}, [], b"", [fmt]
    changes = {}
    rows = plan["segments"]

    def add(a, b, text, role):
        need(len(rows) < 100000 and a < b, "segment limit")
        trimmed = text.strip()
        left, right = text[:len(text)-len(text.lstrip())], text[len(text.rstrip()):]
        if trimmed:
            edits.append((a, b, len(rows), left, right))
            rows.append(dict(id=str(len(rows)+1), part=part, role=role, source=trimmed, target=None))

    def edit(a, b, data):
        edits.append((a, b, data, "", ""))

    for part in parts:
        edits = changes[part] = []
        if fmt in PLAIN:
            need(b"\0" not in raw, "NUL")
            tool("editorial_text")["extract"](raw, fmt, add)
        else:
            xml_runs(files[part], fmt, add, edit, lang)
    need(rows, "no editable text")
    return plan, files, entries, comment, changes


def render(bundle, plan):
    expected, files, entries, comment, changes = bundle
    rows = plan.get("segments") if isinstance(plan, dict) else None
    need(isinstance(rows, list) and all(isinstance(r, dict) for r in rows) and
         dict(plan, segments=[dict(r, target=None) for r in rows]) == expected, "source / structure / settings")
    fmt = expected["format"]
    for row in rows:
        text = row.get("target")
        need(isinstance(text, str) and text.strip() and text.strip() == text and
             not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text), "target "+row["id"])
        need(re.findall(r"[\r\n\t]", text) == re.findall(r"[\r\n\t]", row["source"]), "line breaks")
        if fmt in ("tex","latex"):
            need(not re.search(r"[\\{}$%#^&~_]", text), "TeX control")
    issues = tool("integrity")["inspect_pairs"]([r["source"] for r in rows], [r["target"] for r in rows], "."+fmt)
    need(not any(i["error"] for i in issues), "integrity "+str(issues[:3]))
    encode = tool("editorial_text")["encode_rtf"] if fmt == "rtf" else None
    result = files.copy()
    for part, spans in changes.items():
        raw = files[part]
        out = bytearray()
        pos = 0
        for a, b, k, left, right in spans:
            need(pos <= a < b <= len(raw), "offset")
            out.extend(raw[pos:a])
            if isinstance(k, bytes):
                value = k
            else:
                r = rows[k]
                text = left+r["target"]+right
                if r["source"] == r["target"]:
                    value = raw[a:b]
                elif encode:
                    value = encode(text)
                elif fmt in PLAIN:
                    value = text.encode()
                else:
                    value = html.escape(text, quote=False).replace("\r","&#13;").encode()
            out.extend(value)
            pos = b
        result[part] = bytes(out)+raw[pos:]
    if not entries:
        return result[fmt]
    from copy import copy
    buffer = BytesIO()
    with zipfile.ZipFile(buffer,"w") as z:
        z.comment = comment
        for info in entries:
            z.writestr(copy(info), result[info.filename])
    return buffer.getvalue()


def check(bundle, raw, settings, targets=None):
    expected = bundle[0]
    actual = scan(raw, expected["format"], settings, expected["unit"], expected["volume"])[0]
    rows = []
    for a,b in zip(expected["segments"], actual["segments"], strict=True):
        need((a["part"],a["role"]) == (b["part"],b["role"]), "segment position")
        rows.append(dict(a, target=b["source"]))
    if targets is not None:
        need(targets == rows, "reopened text")
    need(render(bundle, dict(expected, segments=rows)) == raw, "changed markup, controls or assets")
    return " ".join(" ".join(row["target"] for row in rows).casefold().split())


def delivery(args, settings):
    fmt = args.source.suffix[1:].lower()
    need(args.final.suffix.lower() == "."+fmt, "extension")
    try:
        return check(scan(load(args.source), fmt, settings, args.unit, args.volume), load(args.final), settings)
    except (zipfile.BadZipFile, zlib.error, ET.ParseError, expat.ExpatError, EOFError, RuntimeError) as exc:
        raise ValueError("editorial file: "+str(exc)) from exc


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--project", type=Path, required=True)
    cli.add_argument("--unit", required=True)
    cli.add_argument("--volume")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--apply", type=Path)
    group.add_argument("--compare", action="store_true")
    args = cli.parse_args(argv)
    try:
        parse = tool("configure")["parse"]
        config = parse(load(args.project/"projeto.json"))["convencoes"]["configuracao"]
        need(args.volume or not any(k.startswith("volume/") for k in config["overrides"]), "--volume")
        settings = tool("hybrid")["effective"](config, args.unit, args.volume)
        fmt = args.source.suffix[1:].lower()
        bundle = scan(load(args.source), fmt, settings, args.unit, args.volume)
        if args.apply or args.compare:
            need(args.output.suffix.lower() == "."+fmt, "extension")
            if args.compare:
                check(bundle, load(args.output), settings)
                print(json.dumps(dict(ok=True, segments=len(bundle[0]["segments"]))))
                return 0
            plan = parse(load(args.apply))
            result = render(bundle, plan)
            need(len(result) <= LIMIT, "16 MiB")
            check(bundle, result, settings, plan["segments"])
        else:
            need(args.output.suffix.lower() == ".json", "plan.json")
            result = json.dumps(bundle[0], ensure_ascii=False, indent=2).encode()
        need(len(result) <= LIMIT, "16 MiB")
        with args.output.open("xb") as f:
            f.write(result)
        print(json.dumps(dict(output=str(args.output), sha256=sha256(result).hexdigest(),
                              segments=len(bundle[0]["segments"]))))
        return 0
    except (ValueError, KeyError, IndexError, OSError, AttributeError, TypeError, RuntimeError,
            zipfile.BadZipFile, zlib.error, ET.ParseError, expat.ExpatError, EOFError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
