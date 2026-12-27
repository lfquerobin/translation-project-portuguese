"""Lê documentos locais sem executar conteúdo incorporado."""
from hashlib import sha256
from html import escape, unescape
from html.parser import HTMLParser
from io import BytesIO
import posixpath
import re
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from xml.parsers import expat
from zipfile import ZipFile

PLAIN = {".txt", ".md", ".markdown", ".srt", ".vtt"}
WEB = {".htm", ".html", ".xhtml"}
PACK = {".docx", ".odt", ".pptx", ".epub", ".xlsx"}
WORD = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DRAW = "http://schemas.openxmlformats.org/drawingml/2006/main"
ODF = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    with path.open("rb") as stream:
        data = stream.read((64 << 20) + 1)
    check(len(data) <= 64 << 20, "Arquivo acima de 64 MiB")
    return data


def decode(data):
    check(len(data) <= 16 << 20, "Texto acima de 16 MiB")
    offset = data.find(b"\0")
    if offset < 0:
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError as error:
            offset = error.start
    line = 1 + data.count(b"\n", 0, offset) + data.count(b"\r", 0, offset) - data.count(b"\r\n", 0, offset)
    raise ValueError(
        f"Texto utf-8 inválido ou com NUL no byte {offset}, linha {line}. "
        "Confira a codificação de origem e exporte uma cópia em UTF-8.")


TIME = r"(?:(?:\d{2,}):)?[0-5]\d:[0-5]\d(?:[.,]\d{3})?"
TIMING = re.compile(rf"({TIME})[ \t]+-->[ \t]+({TIME})(?:[ \t]+.*)?")


def milliseconds(value):
    clock, _, fraction = value.replace(",", ".").partition(".")
    result = 0
    for field in clock.split(":"):
        result = 60 * result + int(field)
    return result * 1000 + int(fraction or 0)


def lines(text, kind, add):
    timing = None
    payload = False
    block = []
    cue = 0
    matches = re.finditer(r"([^\r\n]*)(?:\r\n?|\n|$)", text)
    for number, match in enumerate(matches, 1):
        value = match[1]
        start = match.start()
        if start == 0 and value.startswith("\ufeff"):
            start += 1
            value = value[1:]
        if kind not in {".srt", ".vtt"}:
            add(start, match.end(1), value)
        elif not value.strip():
            if timing is not None:
                check(payload, f"Legenda vazia no bloco {cue}, linha {timing_line}")
            elif block:
                check(kind == ".vtt" and block[0].split()[0] in {"WEBVTT", "NOTE", "STYLE", "REGION"},
                      f"Bloco de legenda sem tempo (bloco {cue + 1}, linha {number - len(block)})")
            timing = None
            block.clear()
        elif "-->" in value:
            cue += 1
            timing_line = number
            position = f"bloco {cue}, linha {number}"
            check(timing is None, f"Falta separador antes da legenda ({position}). Insira uma linha vazia.")
            times = TIMING.fullmatch(value.strip())
            check(len(block) <= 1 and value.count("-->") == 1
                  and times and milliseconds(times[1]) < milliseconds(times[2]),
                  f"Tempo de legenda inválido ou separador ausente ({position})")
            timing = value
            payload = False
        elif timing is not None:
            add(start, match.end(1), value, timing)
            payload = True
        else:
            block.append(value)


class Page(HTMLParser):
    def __init__(self, text, add):
        super().__init__(convert_charrefs=False)
        self.offsets = [0] + [m.end() for m in re.finditer("\n", text)]
        self.text = text
        self.add = add
        self.hidden = []
        self.start = self.end = 0
        self.feed(text)
        self.close()
        self.flush()

    def flush(self):
        if self.end > self.start:
            self.add(self.start, self.end, unescape(self.text[self.start:self.end]))

    def handle_data(self, data):
        if self.hidden:
            return
        line, col = self.getpos()
        start = self.offsets[line - 1] + col
        if start != self.end:
            self.flush()
            self.start = start
        self.end = start + len(data)

    def handle_entityref(self, name):
        line, col = self.getpos()
        end = self.offsets[line - 1] + col + 1 + len(name)
        self.handle_data("&" + name + (";" if self.text[end:end+1] == ";" else ""))

    def handle_charref(self, name):
        self.handle_entityref("#" + name)

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "template"}:
            self.hidden.append(tag)

    def handle_endtag(self, tag):
        if self.hidden and self.hidden[-1] == tag:
            self.hidden.pop()


def xml_text(data):
    text = decode(data)
    check("<!ENTITY" not in text and "<![CDATA[" not in text
          and not re.search(r'<\?xml\b[^>]*encoding=["\'](?!utf-8["\'])', text, re.I),
          "Codificação XML, entidades ou CDATA sem suporte")
    return text


def xml_parts(data, kind, add):
    xml_text(data)
    parser = expat.ParserCreate(namespace_separator="|")
    stack = []
    pending = []
    gap = []
    space_budget = 16 << 20
    office = kind in {".docx", ".pptx", ".odt"}
    breaks = {WORD + "|tab": "\t", WORD + "|br": "\n", WORD + "|cr": "\n",
              DRAW + "|br": "\n", ODF + "|tab": "\t", ODF + "|line-break": "\n"}
    start = 0

    def flush(*args):
        if pending:
            value = "".join(pending)
            if office and not value.strip():
                gap.append(value)
            else:
                add(start, parser.CurrentByteIndex, value, separator="".join(gap))
                gap.clear()
            pending.clear()

    def push(name, attrs):
        nonlocal space_budget
        check(len(stack) < 256, "XML profundo demais")
        flush()
        if office:
            if name in {WORD + "|p", DRAW + "|p", ODF + "|p", ODF + "|h"}:
                gap.clear()
            elif name in breaks:
                gap.append(breaks[name])
            elif kind == ".odt" and name == ODF + "|s":
                count = attrs.get(ODF + "|c", "1")
                check(re.fullmatch(r"[0-9]{1,8}", count) and 0 < int(count) <= space_budget,
                      "Quantidade de espaços ODT inválida ou excessiva")
                space_budget -= int(count)
                gap.append(" " * int(count))
        stack.append(name)

    def pop(name):
        flush()
        stack.pop()

    def chars(value):
        nonlocal start
        if not stack:
            return
        name = stack[-1]
        if kind == ".docx":
            use = name in {WORD + "|t", DRAW + "|t"}
        elif kind == ".pptx":
            use = name == DRAW + "|t"
        elif kind == ".odt":
            use = any(tag in stack for tag in (ODF + "|p", ODF + "|h"))
        else:
            use = not any(tag.split("|")[-1] in {"script", "style", "template"} for tag in stack)
        if use:
            if not pending:
                start = parser.CurrentByteIndex
            pending.append(value)

    parser.StartElementHandler = push
    parser.EndElementHandler = pop
    parser.CharacterDataHandler = chars
    parser.CommentHandler = parser.ProcessingInstructionHandler = flush
    try:
        parser.Parse(data, True)
    except expat.ExpatError as error:
        raise ValueError(str(error)) from error


def members(book, kind):
    names = book.namelist()
    check(len(names) <= 10000 and len(set(names)) == len(names)
          and sum(item.file_size for item in book.infolist()) <= 128 << 20,
          "Pacote excessivo ou com entradas duplicadas")
    for item in book.infolist():
        name = item.filename
        check(name == item.orig_filename and not item.flag_bits & 1
              and item.compress_type in (0, 8) and not re.search(r"[:\\]", name)
              and not set(name.rstrip("/").split("/")) & {"", ".", ".."}
              and not name.lower().endswith(("vbaproject.bin", "encryption.xml", "signatures.xml"))
              and not name.lower().startswith("_xmlsignatures/"), "Pacote inseguro ou protegido")
    if kind == ".xlsx":
        check("xl/workbook.xml" in names and "[Content_Types].xml" in names, "XLSX inválido")
        return sorted(n for n in names if n == "xl/sharedStrings.xml"
                      or re.fullmatch(r"xl/worksheets/[^/]+\.xml", n))
    if kind == ".docx":
        return ["word/document.xml"] + sorted(n for n in names if re.fullmatch(
            r"word/(?:footnotes|endnotes|header\d+|footer\d+)\.xml", n))
    if kind == ".odt":
        return ["content.xml"]

    def root(name):
        return ET.fromstring(xml_text(book.read(name)))

    if kind == ".pptx":
        links = {r.get("Id"): r.attrib["Target"] for r in root("ppt/_rels/presentation.xml.rels")}
        slides = []
        for slide in root("ppt/presentation.xml").findall("./{*}sldIdLst/{*}sldId"):
            key = slide.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
            name = posixpath.normpath(posixpath.join("ppt", links[key])).lstrip("/")
            check(name.startswith("ppt/slides/"), "Caminho de slide inválido")
            slides.append(name)
        check(len(slides) == len(set(slides)), "Slide repetido")
        return slides
    opf = root("META-INF/container.xml").find(".//{*}rootfile")
    check(opf is not None, "Pacote EPUB ausente")
    path = opf.attrib["full-path"]
    package = root(path)
    pages = {n.attrib["id"]: posixpath.normpath(posixpath.join(
        posixpath.dirname(path), unquote(n.attrib["href"], errors="strict")))
        for n in package.findall("./{*}manifest/{*}item")
        if n.get("media-type") in {"application/xhtml+xml", "text/html"}}
    order = [n.attrib["idref"] for n in package.findall("./{*}spine/{*}itemref")]
    return list(dict.fromkeys(pages[key] for key in order + list(pages) if key in pages))


class Structure:
    def __init__(self):
        self.digest = sha256()

    def field(self, data):
        if isinstance(data, str):
            data = data.encode()
        self.digest.update(len(data).to_bytes(8, "big"))
        self.digest.update(data)

    def record(self, name, data, spans=()):
        self.field(name)
        self.field(str(len(spans)))
        last = 0
        for begin, end, _ in spans:
            self.field(data[last:begin])
            last = end
        self.field(data[last:])


LOCALIZATION = {".csv", ".tsv", ".json", ".xlsx"}


def unique_fields(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "Chave JSON duplicada")
    return result


def json_strings(text, add):
    import json

    def invalid(value):
        raise ValueError(value)

    # Decodifique para validar e localizar, substitua apenas os valores de texto.
    body = text.removeprefix("\ufeff")
    tree = json.loads(body, object_pairs_hook=unique_fields, parse_constant=invalid)
    check(isinstance(tree, (dict, list)), "Esperado objeto ou lista JSON")
    tokens = iter(re.finditer(r'"(?:[^"\\]|\\.)*"', text))

    def walk(value, path):
        if isinstance(value, dict):
            for key, item in value.items():
                next(tokens)
                walk(item, path + "/" + key.replace("~", "~0").replace("/", "~1"))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, path + "/" + str(index))
        elif isinstance(value, str):
            token = next(tokens)
            add(token.start(), token.end(), value, path)

    walk(tree, "")


def table_strings(text, kind, add):
    sep = "," if kind == ".csv" else "\t"
    field = re.compile(r'("(?:[^"]|"")*"|[^"\r\n' + sep + r']*)(' + sep + r'|\r\n?|\n|\Z)')
    pos = int(text.startswith("\ufeff"))
    row = column = 1
    while pos < len(text):
        match = field.match(text, pos)
        check(match is not None, "Aspas inválidas na linha " + str(row))
        raw, end = match.groups()
        value = raw[1:-1].replace('""', '"') if raw.startswith('"') else raw
        if not re.match(r"^[=+@-]", value.lstrip()) and not re.fullmatch(r"\s*[\d.,]+\s*", value):
            add(pos, match.end(1), value, f"R{row}C{column}")
        pos = match.end()
        if end == sep:
            column += 1
        else:
            row += 1
            column = 1


def sheet_strings(raw, name, add):
    xml_text(raw)
    parser = expat.ParserCreate(namespace_separator="|")
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main|"
    stack = []
    shared = name == "xl/sharedStrings.xml"
    index = -1
    start = None
    address = ""
    content = []

    def push(tag, attrs):
        nonlocal index, address
        check(start is None, "Texto aninhado na planilha")
        local = tag.removeprefix(ns)
        stack.append(local)
        if len(stack) == 1:
            check(local == ("sst" if shared else "worksheet"), "XML de planilha desconhecido")
        if local == "si":
            index += 1
            address = "shared/" + str(index)
        elif local == "c":
            address = attrs.get("r", "") if attrs.get("t") == "inlineStr" else ""
            check(address or attrs.get("t") != "inlineStr", "inlineStr: @r")

    def chars(value):
        nonlocal start
        if stack[-1] == "t" and address and "rPh" not in stack and (shared or "is" in stack):
            if start is None:
                start = parser.CurrentByteIndex
            content.append(value)

    def pop(tag):
        nonlocal start, address
        if start is not None:
            add(start, parser.CurrentByteIndex, "".join(content), address)
            content.clear()
            start = None
        if stack.pop() in ("si", "c"):
            address = ""

    parser.StartElementHandler = push
    parser.CharacterDataHandler = chars
    parser.EndElementHandler = pop
    try:
        parser.Parse(raw, True)
    except expat.ExpatError as error:
        raise ValueError(str(error)) from error


def encode_field(kind, value):
    import json
    if kind == ".json":
        return json.dumps(value, ensure_ascii=False)
    if kind == ".xlsx":
        check(len(value.encode("utf-16-le")) <= 65534, "Texto longo demais")
        return escape(value, quote=False).replace("\r", "&#13;").encode()
    check(not re.match(r"^[=+@-]", value.lstrip()), "Prefixo inseguro na tabela")
    return '"' + value.replace('"', '""') + '"'


def check_local_targets(rows, kind):
    targets = []
    for row in rows:
        source, value = row["source"], row.get("target")
        check(isinstance(value, str) and value.strip() and "\0" not in value,
              "Falta tradução em " + row["location"])
        marks = r"</?[\w:.-]+(?:\s[^<>]*)?/?>|%(?:\d+\$)?[-+0 #]*\d*(?:\.\d+)?[diuoxXfFeEgGcs]|%%|\{[^{}]*\}"
        check(re.findall(r"[\r\n\t]", source) == re.findall(r"[\r\n\t]", value),
              row["location"] + ": CR/LF/TAB")
        check(re.findall(marks, source) == re.findall(marks, value),
              "Marcação ou variáveis alteradas em " + row["location"])
        targets.append(value)
    issues = inspect_local([r["source"] for r in rows], targets, kind)
    check(not any(i["error"] or i["code"] == "hard_break" for i in issues),
          "Falha de integridade: " + str(issues[:3]))
    return targets


def localized_copy(data, kind, plan):
    check(kind in LOCALIZATION and isinstance(plan, dict), "Plano de localização inválido")
    expected, spans, parts = scan_local(data, kind)
    rows = plan.get("segments")
    check(isinstance(rows, list) and all(isinstance(r, dict) for r in rows)
          and dict(plan, segments=[dict(r, target=None) for r in rows]) == expected,
          "Fonte, ordem ou segmento diferente")
    targets = check_local_targets(rows, kind)
    for name, original in parts.items():
        chunks = []
        last = 0
        for start, end, index in spans[name]:
            chunks.append(original[last:start])
            value = targets[index]
            chunks.append(original[start:end] if value == rows[index]["source"]
                          else encode_field(kind, value))
            last = end
        chunks.append(original[last:])
        parts[name] = b"".join(chunks) if kind == ".xlsx" else "".join(chunks).encode()
    if kind == ".xlsx":
        buf = BytesIO()
        with ZipFile(BytesIO(data)) as book, ZipFile(buf, "w") as output:
            output.comment = book.comment
            for item in book.infolist():
                name = item.filename
                output.writestr(item, parts[name] if name in parts else book.read(item))
        result = buf.getvalue()
    else:
        result = parts[""]
    check(len(result) <= 64 << 20, "Saída grande demais")
    reopened = scan_local(result, kind)[0]
    check(reopened["structure"] == expected["structure"]
          and [r["source"] for r in reopened["segments"]] == targets,
          "Estrutura ou texto alterado")
    return result


def compare_local(source, final, kind):
    original = scan_local(read(source), kind)[0]
    translated = scan_local(read(final), kind)[0]
    check(original["structure"] == translated["structure"], "structure")
    rows = [dict(a, target=b["source"]) for a, b in
            zip(original["segments"], translated["segments"], strict=True)]
    check_local_targets(rows, kind)


def inspect_local(*args):
    if __package__:
        from .integrity import inspect_pairs
    else:
        import runpy
        from pathlib import Path
        inspect_pairs = runpy.run_path(str(Path(__file__).with_name("integrity.py")))["inspect_pairs"]
    return inspect_pairs(*args)


def scan(data, kind):
    return scan_local(data, kind)[0]


def scan_local(data, kind):
    check(kind in PLAIN | WEB | PACK | LOCALIZATION, "Formato de documento sem suporte")
    segments = []
    separators = []
    structure = Structure()
    spans = {}
    parts = {}

    def parse(name, raw):
        positions = spans[name] = []

        def add(begin, end, value, timing=None, *, separator=""):
            if value.strip():
                check(len(segments) < 100000, "Excesso de segmentos")
                positions.append((begin, end, len(segments)))
                segments.append(dict(id=len(segments)+1, part=name, source=value, target=None))
                if timing is not None:
                    segments[-1]["location" if kind in LOCALIZATION else "timing"] = timing
                if separator:
                    separators.append(dict(before=len(segments), text=separator))

        if kind == ".xlsx":
            parts[name] = raw
            sheet_strings(raw, name, add)
        elif kind in LOCALIZATION:
            parts[name] = text = decode(raw)
            if kind == ".json":
                json_strings(text, add)
            else:
                table_strings(text, kind, add)
        elif kind in PACK or kind == ".xhtml":
            xml_parts(raw, kind, add)
        else:
            parts[name] = text = decode(raw)
            if kind in WEB:
                Page(text, add)
            else:
                lines(text, kind, add)
        structure.record(name, raw if kind in PACK or kind == ".xhtml" else text, positions)

    if kind in PACK:
        with ZipFile(BytesIO(data)) as book:
            selected = members(book, kind)
            for name in selected:
                check(book.getinfo(name).file_size <= 16 << 20, "XML grande demais")
                parse(name, book.read(name))
            structure.field(book.comment)
            selected = set(selected)
            for name in book.namelist():
                structure.field(name)
                if name not in selected:
                    structure.field(book.read(name))
    else:
        parse("", data)
    check(segments, "Nenhum texto legível")
    plan = dict(format=kind, sha256=sha256(data).hexdigest(), segments=segments,
                structure=structure.digest.hexdigest())
    if separators:
        plan["separators"] = separators
    return plan, spans, parts

def extrair(caminho):
    if caminho.suffix.lower() == ".pdf":
        from . import pdf
        return pdf.extrair(caminho)
    return scan(read(caminho), caminho.suffix.lower())
