"""Confere a fonte e uma cópia opcional sem carregar recursos externos."""
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import re
import unicodedata
from zipfile import ZipFile

from . import integrity
from .documentos import PLAIN, PACK, read, members, scan
from .integridade_md import comparar
from .markdown import analisar_links
from .pdf import extrair

CONTROLS = re.compile(r"[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")
CODECS = ("cp1251", "cp1252", "cp1255", "cp1256", "gbk", "shift_jis", "utf-8-sig")


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = []
        self.assets = []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        style = re.sub(r"\s+", "", fields.get("style") or "").lower()
        if ("hidden" in fields or fields.get("aria-hidden") == "true"
                or "display:none" in style or "visibility:hidden" in style):
            self.hidden.append(self.getpos()[0])
        for key in ("src", "href", "poster", "srcset", "xlink:href"):
            if fields.get(key):
                self.assets.append([tag, key, fields[key]])


def convert(path, destination, encoding):
    kind = path.suffix.lower()
    if kind not in PLAIN | {".html", ".htm", ".xhtml"} or destination.suffix.lower() != kind:
        raise ValueError("Use a mesma extensão de texto compatível")
    if encoding not in CODECS:
        raise ValueError("Selecione uma codificação explícita")
    raw = read(path)
    if len(raw) > 16 << 20 or b"\0" in raw:
        raise ValueError("Texto inválido ou grande demais")
    text = raw.decode(encoding, errors="strict")
    if kind in {".html", ".htm", ".xhtml"}:
        text = re.sub(r"""(?i)(<\?xml\b[^>]*?\bencoding\s*=\s*['"]|<meta\b[^>]*?\bcharset\s*=\s*['"]?)[\w.-]+""",
                      r"\g<1>UTF-8", text)
    data = text.encode("utf8")
    if len(data) > 16 << 20:
        raise ValueError("Saída UTF-8 excede 16 MiB")
    with destination.open("xb") as stream:
        stream.write(data)
    return dict(output=str(destination), sha256=sha256(data).hexdigest(), encoding="utf-8")


def inspect(path):
    kind = path.suffix.lower()
    if kind == ".pdf":
        plan = extrair(path)
    else:
        raw = read(path)
        plan = scan(raw, kind)
    rows = plan["segments"]
    info = dict(sha256=plan["sha256"], segments=len(rows), resources={}, links=[],
                hidden=[], unicode=[], bidi=[], mixed=[], layout_review=plan.get("layout_review", []),
                geometry_review=plan.get("geometry_review", []))
    if kind in PACK:
        with ZipFile(BytesIO(raw)) as book:
            selected = set(members(book, kind))
            for name in book.namelist():
                if name not in selected:
                    info["resources"][name] = sha256(book.read(name)).hexdigest()
                elif kind == ".epub":
                    markup(info, name, book.read(name).decode("utf8"))
                elif kind in {".docx", ".pptx", ".odt"}:
                    pattern = rb'<(?:\w+:)?(?:vanish|webHidden)\b|(?:show="0"|text:display="none")'
                    if re.search(pattern, book.read(name)):
                        info["hidden"].append([name, None])
    elif kind in {".html", ".htm", ".xhtml", ".md", ".markdown"}:
        markup(info, "", raw.decode("utf8"))
    if kind in {".md", ".markdown"}:
        links = analisar_links(raw.decode("utf-8-sig"))
        info["links"].extend(["", "img" if l.imagem else "a", "md", l.destino] for l in links)
    for row in rows:
        text = row["source"]
        if "\ufffd" in text or any(unicodedata.category(c) == "Cc" and c not in "\n\r\t" for c in text):
            info["unicode"].append(row["id"])
        if CONTROLS.search(text):
            info["bidi"].append(row["id"])
        directions = {unicodedata.bidirectional(c) for c in text}
        if directions & {"R", "AL"} and directions & {"L", "EN", "AN"}:
            info["mixed"].append(row["id"])
    return info, plan, raw.decode("utf-8-sig") if kind in {".md", ".markdown"} else None


def markup(info, name, text):
    parser = Markup()
    parser.feed(text)
    parser.close()
    info["hidden"].extend([name, line] for line in parser.hidden)
    info["links"].extend([name, *entry] for entry in parser.assets)


def audit(path, copy=None, policy=None):
    source, original, text = inspect(path)
    errors = []
    result = dict(source=source, errors=errors)
    if copy:
        if path.suffix.lower() != copy.suffix.lower():
            raise ValueError("Use a mesma extensão")
        target, translated, new = inspect(copy)
        result["copy"] = target
        if text is not None:
            errors.extend(comparar(text, new))
        for key in ("resources", "links"):
            if source[key] != target[key]:
                errors.append("Inventário alterado " + key)
        if original.get("structure") != translated.get("structure"):
            errors.append("Estrutura fixa alterada")
        if original.get("pages") != translated.get("pages"):
            errors.append("Número de páginas alterado")
        if original["format"] != "pdf":
            def marks(plan):
                return [(r.get("part"), r.get("timing"), CONTROLS.findall(r["source"]))
                        for r in plan["segments"]]
            if marks(original) != marks(translated):
                errors.append("Confira segmentos, tempos e controles de direção")
        if set(target["unicode"]) - set(source["unicode"]):
            errors.append("Novos caracteres Unicode suspeitos")
    result["integrity"] = []
    if copy:
        a, b = ([r["source"] for r in p["segments"]] for p in (original, translated))
        kind = path.suffix.lower()
        aligned = len(a) == len(b) and kind != ".pdf"
        result["aligned"] = aligned
        result["integrity"] = integrity.inspect_pairs(
            a if aligned else ["\n".join(a)], b if aligned else ["\n".join(b)],
            kind, integrity.load_policy(policy))
        if not aligned:
            result["integrity"] = [x for x in result["integrity"]
                                   if x["code"] in ("number","unit","currency","date_time","placeholder","invisible")]
            if policy:
                result["integrity"].append(dict(segment=1, code="unaligned_policy", error=False))
        errors.extend(f'{x["code"]} #{x["segment"]}' for x in result["integrity"] if x["error"])
    elif policy:
        raise ValueError("A política exige comparação")
    result["review"] = any(not x["error"] for x in result["integrity"])
    result["ok"] = not errors and not result["review"]
    return result
