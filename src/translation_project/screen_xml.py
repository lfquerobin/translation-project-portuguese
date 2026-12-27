"""Static XML reader for timed text and Final Draft screenplay copies."""
from fractions import Fraction
import re
from xml.parsers import expat

TT = "http://www.w3.org/ns/ttml"
PARAM = TT + "#parameter|"
LANG = "http://www.w3.org/XML/1998/namespace|lang"


def need(ok, field):
    if not ok:
        raise ValueError(field)


def clock(value, rate, nominal, ticks):
    value = value.strip()
    offset = re.fullmatch(r"(\d+(?:\.\d+)?)(ms|h|m|s|f|t)", value)
    if offset:
        unit = {"ms": Fraction(1, 1000), "h": 3600, "m": 60, "s": 1,
                "f": 1/rate, "t": 1/ticks}[offset[2]]
        return Fraction(offset[1]) * unit
    m = re.fullmatch(r"(\d{2,}):([0-5]\d):([0-5]\d)(?:(\.\d+)|:(\d{2,}))?", value)
    need(m, "TTML time " + value)
    h, minute, sec, decimal, frame = m.groups("0")
    need(int(frame) < nominal, "TTML frame")
    return int(h)*3600 + int(minute)*60 + int(sec) + Fraction(decimal) + int(frame)/rate


def timing(attrs):
    need(attrs.get(PARAM+"timeBase", "media") == "media" and
         attrs.get(PARAM+"dropMode", "nonDrop") == "nonDrop" and
         attrs.get(PARAM+"subFrameRate", "1") == "1", "TTML media time")
    nominal = int(attrs.get(PARAM+"frameRate", "30"))
    mult = attrs.get(PARAM+"frameRateMultiplier", "1 1").split()
    need(len(mult) == 2 and all(x.isdigit() and int(x) > 0 for x in mult) and nominal > 0, "frameRate")
    rate = Fraction(nominal * int(mult[0]), int(mult[1]))
    ticks = int(attrs[PARAM+"tickRate"]) if PARAM+"tickRate" in attrs else (
        rate if PARAM+"frameRate" in attrs else 1)
    need(ticks > 0, "tickRate")
    return lambda t: clock(t, rate, nominal, Fraction(ticks))


def extract(raw, fmt, add, target_language=None):
    raw.decode("utf-8-sig")
    need(len(raw) <= 16777216 and b"\0" not in raw and not re.search(
        br'<!DOCTYPE|<!ENTITY|<!\[CDATA\[|<\?xml\b[^>]*encoding\s*=\s*["\x27](?!utf-8["\x27])', raw, re.I),
        "UTF-8 XML / DTD")
    fdx = fmt == "fdx"
    parser = expat.ParserCreate(namespace_separator="|")
    stack, cues, chunks = [], [], []
    start = None
    paragraph = None
    speaker = ""
    index = 0
    parse_time = None
    lang_edit = None
    seen_ids = set()
    spaces = [False]

    def flush():
        nonlocal start
        if start is None:
            return
        value = "".join(chunks)
        chunks.clear()
        if paragraph is not None:
            if fdx:
                paragraph["text"].append(value)
            else:
                paragraph["text"][-1].append(value)
            if paragraph["translate"] and value.strip():
                add(start, parser.CurrentByteIndex, value, paragraph["role"], paragraph["id"],
                    speaker if paragraph["role"] in ("Dialogue", "Parenthetical") else "", paragraph.get("times"))
        start = None

    def push(tag, attrs):
        nonlocal parse_time, paragraph, lang_edit, index
        flush()
        name = tag.split("|")[-1]
        space = attrs.get(LANG[:-4]+"space")
        spaces.append(spaces[-1] if space is None else space == "preserve")
        if not stack:
            if fdx:
                need(name == "FinalDraft" and attrs.get("DocumentType", "Script") == "Script", "FDX Script")
            else:
                need(tag == TT+"|tt", "TTML namespace")
                parse_time = timing(attrs)
                if target_language:
                    need(re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", target_language),
                         "target_language")
                    offset = parser.CurrentByteIndex
                    root = re.match(br"""<[^ \t\r\n/>]+(?:[^>"']|"[^"]*"|'[^']*')*>""", raw[offset:])
                    need(root, "TTML root")
                    match = re.search(br"""\sxml:lang\s*=\s*(["'])(.*?)\1""", root[0])
                    if match:
                        lang_edit = (offset+match.start(2), offset+match.end(2), target_language.encode())
                    else:
                        end = offset+root.end()-1
                        lang_edit = (end, end, b' xml:lang="'+target_language.encode()+b'"')
        if fdx:
            if name == "Paragraph" and stack[:2] == ["FinalDraft", "Content"]:
                need(paragraph is None, "nested FDX paragraph")
                index += 1
                role = attrs.get("Type", "")
                editable = role in ("Action", "Dialogue", "Parenthetical", "Scene Heading",
                                    "Transition", "Shot", "General", "Lyrics")
                paragraph = dict(role=role, id=str(index), text=[], translate=editable)
        else:
            need(not any(k.split("|")[-1] == "backgroundImage" for k in attrs)
                 and name != "image" and "imsc1/image" not in " ".join(attrs.values()), "IMSC image")
            if name in ("body", "div", "p") or paragraph is not None:
                need(tag.startswith(TT+"|") and attrs.get("timeContainer", "par") == "par", "TTML parallel")
                if name != "p":
                    need(not set(attrs).intersection(("begin", "end", "dur")), "nested timing")
                need(not stack or LANG not in attrs, "nested xml:lang")
            if name == "p" and "body" in stack:
                need(paragraph is None and "begin" in attrs and ("end" in attrs or "dur" in attrs), "p timing")
                begin = parse_time(attrs["begin"])
                ends = []
                if "end" in attrs:
                    ends.append(parse_time(attrs["end"]))
                if "dur" in attrs:
                    ends.append(begin + parse_time(attrs["dur"]))
                times = [round(1000*begin), round(1000*min(ends))]
                need(times[1] > times[0], "TTML interval")
                index += 1
                uid = attrs.get("http://www.w3.org/XML/1998/namespace|id", str(index))
                need(uid not in seen_ids, "TTML id")
                seen_ids.add(uid)
                paragraph = dict(id=uid, text=[[]], role="subtitle", translate=True, times=times,
                                 controls=[(name, attrs)], preserve=spaces[-1])
            elif paragraph is not None:
                need(spaces[-1] == paragraph["preserve"], "mixed xml:space")
                need(name in ("br", "span"), "TTML inline "+name)
                paragraph["controls"].append((name, attrs))
                if name == "br":
                    paragraph["text"].append([])
        stack.append(name)

    def chars(value):
        nonlocal start
        if paragraph is not None and (not fdx or stack[-1] == "Text"):
            if start is None:
                start = parser.CurrentByteIndex
            chunks.append(value)

    def pop(tag):
        nonlocal paragraph, speaker
        flush()
        spaces.pop()
        name = stack.pop()
        if paragraph is not None and name == ("Paragraph" if fdx else "p"):
            if fdx:
                if paragraph["role"] == "Character":
                    speaker = "".join(paragraph["text"]).strip()
                elif paragraph["role"] not in ("Parenthetical", "Dialogue"):
                    speaker = ""
            else:
                lines = ["".join(line) for line in paragraph["text"]]
                if not paragraph["preserve"]:
                    lines = [re.sub(r"[ \t\r\n]+", " ", line).strip() for line in lines]
                cues.append((*paragraph["times"], "\n".join(lines), tuple(paragraph["controls"]), "2"))
            paragraph = None
        elif paragraph is not None and not fdx:
            paragraph["controls"].append("/"+name)

    parser.StartElementHandler = push
    parser.CharacterDataHandler = chars
    parser.EndElementHandler = pop
    parser.CommentHandler = lambda _: flush()
    parser.ProcessingInstructionHandler = lambda *_: flush()
    try:
        parser.Parse(raw, True)
    except expat.ExpatError as error:
        raise ValueError(str(error)) from error
    need(index, "empty XML")
    return cues, lang_edit
