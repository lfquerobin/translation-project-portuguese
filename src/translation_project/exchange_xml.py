"""UTF-8 bilingual XML. Edit text nodes without interpreting inline codes."""
from xml.dom import minidom as dom
from xml.parsers.expat import ExpatError
import re

LANG = "xml:lang"


def need(ok, field):
    if not ok:
        raise ValueError(field)


def children(node, *names):
    return [n for n in node.childNodes if n.nodeType == n.ELEMENT_NODE
            and n.localName in names and n.namespaceURI == node.namespaceURI]


def one(node, name, optional=False):
    items = children(node, name)
    need(len(items) == 1 or optional and not items, name)
    return items[0] if items else None


def attr(node, key):
    while node.nodeType == node.ELEMENT_NODE:
        if node.hasAttribute(key):
            return node.getAttribute(key)
        node = node.parentNode
    return ""


def lang(node, key, expected, optional=False):
    value = attr(node, key)
    need((optional and not value) or value.lower() == expected.lower(), key + " " + value)


def payload(node):
    """Freeze paired tags, standalone codes, comments and their original order."""
    chunks, gaps, codes = [], [], []

    def mark(value):
        codes.append(value)
        chunks.append("⟦" + str(len(codes)) + "⟧")

    def walk(parent):
        previous = None
        for child in list(parent.childNodes):
            if child.nodeType == child.TEXT_NODE:
                need(previous is None and "⟦" not in child.data, "XML text")
                previous = child
                chunks.append(child.data)
                continue
            gaps.append((parent, child, previous))
            previous = None
            if child.nodeType == child.ELEMENT_NODE and child.localName in ("g", "pc", "mrk", "sub", "hi"):
                mark(child.cloneNode(False).toxml())
                walk(child)
                mark("/" + child.tagName)
            else:
                mark(child.toxml())
        gaps.append((parent, None, previous))

    walk(node)

    def put(value):
        marks = re.findall(r"⟦\d+⟧", value)
        need(marks == [f"⟦{i+1}⟧" for i in range(len(codes))], "inline codes")
        for (parent, after, text), part in zip(gaps, re.split(r"⟦\d+⟧", value), strict=True):
            if text is not None:
                text.data = part
            elif part:
                parent.insertBefore(node.ownerDocument.createTextNode(part), after)

    return "".join(chunks), codes, put


def read(raw, ext, src, dst, add):
    text = raw.decode("utf-8-sig")
    need(not re.search(r"<!ENTITY|<!\[CDATA\[|<!DOCTYPE[^>]*\[|<\?xml\b[^>]*encoding=['\"](?!utf-8['\"])",
                       text, re.I), "XML UTF-8 / DTD")
    # Standard external DTD declarations are preserved. No external resolver.
    try:
        doc = dom.parseString(text.encode())
    except ExpatError as exc:
        raise ValueError(str(exc)) from exc
    root = doc.documentElement
    kind = root.localName
    need(kind in {"xlf": ("xliff",), "xliff": ("xliff",), "tmx": ("tmx",),
                  "tbx": ("martif", "tbx")}[ext], "XML root")
    version = root.getAttribute("version")
    if kind == "xliff":
        need(version in ("1.2", "2.0"), "XLIFF version")
        modern = version == "2.0"
        need(root.namespaceURI == "urn:oasis:names:tc:xliff:document:" + version, "XLIFF namespace")
        for mrk in root.getElementsByTagNameNS(root.namespaceURI, "mrk"):
            need(mrk.getAttribute("translate") != "no" and mrk.getAttribute("mtype") != "protected",
                 "protected inline span")
        if modern:
            lang(root, "srcLang", src)
            lang(root, "trgLang", dst, True)
            if not root.hasAttribute("trgLang"):
                root.setAttribute("trgLang", dst)
        for pos, file in enumerate(children(root, "file"), 1):
            if not modern:
                lang(file, "source-language", src)
                lang(file, "target-language", dst, True)
                if not file.hasAttribute("target-language"):
                    file.setAttribute("target-language", dst)
            tag = "segment" if modern else "trans-unit"
            counts = {}
            for seg in file.getElementsByTagNameNS(root.namespaceURI, tag):
                unit = seg.parentNode if modern else seg
                uid = unit.getAttribute("id")
                need(uid and not children(seg, "seg-source"), "XLIFF id / seg-source")
                counts[unit] = counts.get(unit, 0) + 1
                sid = seg.getAttribute("id") or str(counts[unit])
                key = [pos, uid, sid]
                source = one(seg, "source")
                target = one(seg, "target", True)
                state_node = seg if modern else target
                state = state_node.getAttribute("state") if state_node else ""
                locked = (attr(seg, "translate") == "no" or attr(seg, "approved") == "yes"
                          or state in ("reviewed", "final", "signed-off"))
                lang(source, LANG, src, True)
                if target:
                    lang(target, LANG, dst, True)
                original, codes, _ = payload(source)
                existing, old_codes, setter = payload(target) if target else ("", [], None)
                if not original.strip():
                    continue
                if not locked and not existing and not old_codes:
                    clone = source.cloneNode(True)
                    if target is None:
                        target = doc.createElementNS(root.namespaceURI,
                            (seg.prefix + ":" if seg.prefix else "") + "target")
                        seg.insertBefore(target, source.nextSibling)
                    for child in list(clone.childNodes):
                        target.appendChild(child)
                    _, old_codes, setter = payload(target)
                if not locked:
                    need(old_codes == codes, "inline mismatch " + uid)

                def put(value, setter=setter, target=target, seg=seg, existing=existing):
                    if value == existing:
                        return
                    setter(value)
                    if modern:
                        seg.setAttribute("state", "translated")
                        if seg.hasAttribute("subState"):
                            seg.removeAttribute("subState")
                    elif target.hasAttribute("state"):
                        target.setAttribute("state", "translated")

                add(key, original, existing, locked, put, codes=codes, state=state)
    else:
        memory = kind == "tmx"
        if kind == "tbx":
            need(root.namespaceURI == "urn:iso:std:iso:30042:ed-2", "TBX namespace")
        if memory:
            need(version == "1.4", "TMX version")
            header = one(root, "header")
            if header.getAttribute("srclang") != "*all*":
                lang(header, "srclang", src)
            units = children(one(root, "body"), "tu")
        else:
            units = children(one(one(root, "text"), "body"), "termEntry" if kind == "martif" else "conceptEntry")
        for pos, unit in enumerate(units, 1):
            variants = children(unit, "tuv") if memory else children(unit, "langSet", "langSec")
            def select(language):
                found = [v for v in variants if v.getAttribute(LANG).lower() == language.lower()]
                need(len(found) == 1, "language " + language)
                if memory:
                    return one(found[0], "seg")
                terms = found[0].getElementsByTagNameNS(root.namespaceURI, "term")
                need(len(terms) == 1, "TBX synonyms")
                return terms[0]
            original, codes, _ = payload(select(src))
            existing, other, setter = payload(select(dst))
            need(codes == other and original.strip(), "bilingual pair")
            key = unit.getAttribute("tuid" if memory else "id") or str(pos)
            add([key], original, existing, attr(unit, "translate") == "no", setter, codes=codes)
    return lambda: doc.toxml(encoding="utf-8")
