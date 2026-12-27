"""GNU gettext catalogs in UTF-8. Preserve metadata and comments."""
import json
import re


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(raw, ext, src, dst, add):
    text = raw.decode("utf-8-sig")
    newline = "\r\n" if "\r\n" in text else "\n"
    pieces = re.split(r"((?:\r?\n[ \t]*){2,})", text)
    count = None
    header = False
    for i in range(0, len(pieces), 2):
        entry = pieces[i]
        fields, offsets, flags = {}, {}, set()
        current = None
        lines = entry.splitlines(keepends=True)
        for j, line in enumerate(lines):
            s = line.strip()
            if s.startswith("#,"):
                flags.update(f.strip() for f in s[2:].split(","))
            if not s or s.startswith("#"):
                current = None
                continue
            if s.startswith('"'):
                need(current is not None, "PO continuation")
                offsets[current][1] = j+1
            else:
                m = re.fullmatch(r'(msgctxt|msgid_plural|msgid|msgstr(?:\[\d+\])?)\s+(".*")', s)
                need(m and m[1] not in fields, "PO field")
                current, s = m.groups()
                fields[current] = ""
                offsets[current] = [j, j+1]
            value = json.loads(s)
            need(isinstance(value, str), current)
            fields[current] += value
        if not fields:
            continue
        need("msgid" in fields, "msgid")
        keys = [key for key in fields if key.startswith("msgstr")]

        def write(key, value, lines=lines, offsets=offsets, i=i, fields=fields):
            if key.startswith("msgstr") and fields.get("msgid"):
                for index, line in enumerate(lines):
                    if line.startswith("#,"):
                        values = [f.strip() for f in line[2:].split(",")]
                        if "fuzzy" in values:
                            values.remove("fuzzy")
                            lines[index] = "#, " + ", ".join(values) + newline if values else ""
            start, end = offsets[key]
            tail = newline if lines[end-1].endswith("\n") else ""
            lines[start] = key + " " + json.dumps(value, ensure_ascii=False) + tail
            for j in range(start+1, end):
                lines[j] = ""
            pieces[i] = "".join(lines)

        if not fields["msgid"]:
            need(not header and keys == ["msgstr"], "PO header")
            header = True
            meta = fields["msgstr"]
            need(not re.search(r"(?i)charset=(?!utf-8\b|charset\b)", meta), "PO charset")
            language = re.search(r"(?im)^Language:[ \t]*([^\n]*)", meta)
            if ext == "pot":
                meta = re.sub(r"(?im)^(Language|Plural-Forms):[^\n]*\n?", "", meta)
                meta = re.sub("(?i)charset=CHARSET", "charset=UTF-8", meta)
                meta = meta.rstrip("\n") + "\nLanguage: " + dst.replace("-", "_") + "\n"
                if dst.lower() == "pt-br":
                    meta += "Plural-Forms: nplurals=2; plural=(n > 1);\n"
                write("msgstr", meta)
            elif language and language[1].strip():
                need(language[1].strip().replace("_", "-").lower() == dst.lower(), "PO language")
            rule = re.search(r"(?im)^Plural-Forms:.*?nplurals\s*=\s*(\d+)\s*;.*plural\s*=", meta)
            count = int(rule[1]) if rule else None
            continue
        need(header, "PO header")
        context = fields.get("msgctxt", "")
        plural = fields.get("msgid_plural")
        if plural is not None:
            need(count and 1 <= count <= 12, "Plural-Forms")
            expected = [f"msgstr[{k}]" for k in range(count)]
            need(keys == expected, "msgstr[]")
        else:
            need(keys == ["msgstr"], "msgstr")
        for k, key in enumerate(keys):
            original = fields["msgid"] if k == 0 else plural
            existing = fields[key]
            locked = bool(existing) and "fuzzy" not in flags
            add([context, fields["msgid"], k], original, existing, locked,
                lambda value, key=key, write=write: write(key, value),
                context=context, plural=plural, form=k, flags=sorted(flags))
    need(header, "PO header")
    return lambda: "".join(pieces).encode("utf-8")
