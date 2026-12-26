"""Compose one light novel chapter using only translator-supplied wording.

Run python novel_text.py REQUEST.json. Input keys are choices, details and chapter.
The result is JSON on stdout. No manuscript or source file is opened or modified.

    {"choices":{"3.1":"D","2.1":"A"},"details":{},
     "chapter":{"volume":1,"number":"01","title":"A visita","blocks":[
       {"kind":"dialogue","speaker":"Lia","text":["Bom dia, ",
         {"question":"2.1","variants":{"A":"Sato-san","B":"sr. Sato"}},"!"]},
       {"kind":"thought","original_wrap":"「{text}」","text":"Agora?"},
       {"kind":"image","alt":"A ponte","source":"art/bridge.png"},
       {"text":["Anoiteceu.",{"note":{"source":"Nota da autora."}}]}]}}

Use translator-approved alternatives for 1.1–2.5, 3.3 and 3.4. Each text is a
string, an array of adjacent fragments or one variant object. A fragment may
nest other fragments. For 3.4C give the fragment an id and provide the exact
wording in chapter.characters[speaker][id]. A note accepts source, existing,
essential and detailed. Use source for author notes and existing for editorial
notes present in the supporting edition. Block join lists paragraph policies B and/or C that
attach it to its predecessor. For source order leave blocks separate.
Use title_en for the target wording based on the English title, title_original
for the original title. Custom wrappers use {text} and optionally {speaker}.
Custom headers and filenames accept {number}, {volume} and {title}. Headers
also accept {sources} and {credits}. Filenames must end in .md.
A missing selected alternative is a review issue. Never deliver a draft with
unresolved checks. No text generation or blind word replacement takes place.
"""
import argparse
import json
from pathlib import Path
import re
from string import Formatter
import unicodedata
from urllib.parse import unquote


# Default and last legal option, matching the questionnaire.
SPEC = {
    "1.1":"CD", "1.2":"AD", "1.3":"BC",
    "2.1":"AC", "2.2":"AC", "2.3":"AD", "2.4":"AD", "2.5":"AC", "2.6":"AD",
    "3.1":"CE", "3.2":"AD", "3.3":"AD", "3.4":"AC",
    "4.1":"AC", "4.2":"AC", "4.3":"BD", "4.4":"BD",
}
VARIANT = frozenset("1.1 1.2 1.3 2.1 2.2 2.3 2.4 2.5 3.3 3.4".split())
CUSTOM = {"1.1":"D", "3.1":"E", "3.2":"D", "4.3":"D", "4.4":"D"}
FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')


def require(valid, message):
    if not valid:
        raise ValueError(message)


def string(value, field):
    require(isinstance(value, str) and any(not c.isspace() and unicodedata.category(c) != "Cf" for c in value) and "\0" not in value, field)
    return value.strip()


def number(value, field):
    require(type(value) in (int, str) and re.fullmatch(r"[0-9]{1,9}", str(value)), field)
    return str(value).zfill(2)


def template(pattern, values, field, wrap=False):
    # Disallow expressions, nested fields, attributes and positional indexing.
    parts = list(Formatter().parse(string(pattern, field)))
    for _, name, spec, conversion in parts:
        if name is not None:
            require(name in values and not spec and not conversion, field)
    if wrap:
        require(sum(p[1] == "text" for p in parts) == 1, field + " {text}")
    return pattern.format_map(values)


def file_title(title):
    return FORBIDDEN.sub(" - ", unicodedata.normalize("NFC", title)).strip(" .")


def filename(pattern, fields):
    name = template(pattern, {**fields, "title":file_title(fields["title"])}, "4.4")
    require(name.lower().endswith(".md") and not FORBIDDEN.search(name) and
            name.isprintable() and not name.startswith((".", " ")) and
            not name[:-3].endswith((" ", ".")) and len(name.encode("utf-8")) <= 255 and
            not re.match(r"(?i)^(con|prn|aux|nul|com[1-9]|lpt[1-9]) *\.", name), "4.4 filename")
    return name


def image(block):
    if "source" not in block:
        literal = string(block.get("text"), "image.text")
        match = re.fullmatch(r"!\[([^\n\]]*)\]\(([^\n]+)\)", literal)
        require(match, "image.text")
        alt, source = match.groups()
        if source.startswith("<") and source.endswith(">"):
            source = source[1:-1]
    else:
        alt, source = block.get("alt", ""), string(block["source"], "image.source")
    require(isinstance(alt, str) and "\n" not in alt and "\r" not in alt, "image.alt")
    src = unquote(source)
    require(src and not src.startswith("/") and ".." not in src.split("/") and
            not re.search(r"[<>:\\\x00-\x1f]", src), "image.source")
    alt = alt.replace("[", r"\[").replace("]", r"\]")
    ref = "<"+source+">" if re.search(r"[\s()]", source) else source
    return f"![{alt}]({ref})"


def render(choices, details, chapter):
    """Return a Markdown draft, a safe basename, checks and editorial selection data."""
    require(all(isinstance(x, dict) for x in (choices, details, chapter)), "choices, details, chapter")
    opt = {}
    for k, (default, end) in SPEC.items():
        v = choices.get(k, default)
        require(isinstance(v, str) and len(v) == 1 and "A" <= v <= end, k)
        opt[k] = v
        if v == CUSTOM.get(k):
            pattern = string(details.get(k), k + " details")
            if k in ("3.1","3.2"):
                template(pattern, dict(text="…",speaker="…"), k, True)
            if k == "4.4":
                require(".." not in pattern, "4.4 filename")
    blocks = chapter.get("blocks")
    require(isinstance(blocks, list) and blocks, "chapter.blocks")
    checks, selections, body, notes = [], [], [], []
    chars = chapter.get("characters", {})
    require(isinstance(chars, dict), "chapter.characters")

    def missing(code, where):
        checks.append(f"{code[:3]} · {code} · {where}")
        return "⟦"+code+"⟧"

    def annotate(value, where):
        if isinstance(value, str):
            value = {"source":value}
        require(isinstance(value, dict) and value and
                set(value) <= {"source", "existing", "essential", "detailed"}, "note")
        policy = opt["2.6"]
        # Preserve original notes even when the user declines additions.
        selected = ["source"]
        if policy != "D":
            selected.append("existing")
        if policy in ("B","C"):
            if policy == "C" and "detailed" in value:
                selected.append("detailed")
            else:
                selected.append("essential")
        refs = []
        for key in selected:
            if key in value:
                note = string(value[key], "note."+key)
                index = len(notes)+1
                notes.append(dict(id=index, kind=key, text=note, at=where))
                refs.append(f"[^n{index}]")
        return "".join(refs)

    def wording(fragment, where, speaker="", depth=0):
        require(depth < 24, "variants.depth")
        if isinstance(fragment, str):
            require("\0" not in fragment, where)
            return fragment
        if isinstance(fragment, list):
            return "".join(wording(f, where, speaker, depth+1) for f in fragment)
        require(isinstance(fragment, dict), where)
        if "note" in fragment:
            return annotate(fragment["note"], where)
        k = fragment.get("question")
        require(isinstance(k, str) and k in VARIANT, where+" question")
        variants = fragment.get("variants", {})
        require(isinstance(variants, dict), where+" variants")
        choice = opt[k]
        if k == "3.4" and choice == "C":
            who = string(fragment.get("speaker") or speaker or "???", where)
            tick = string(fragment.get("id"), "3.4 id")
            table = chars.get(who, {})
            require(isinstance(table, dict), "3.4 characters")
            selected = table.get(tick)
        else:
            selected = variants.get(choice)
        if selected is None or selected == []:
            return missing(k+choice, where)
        selections.append(dict(at=where, question=k, choice=choice))
        return wording(selected, where, speaker, depth+1)

    def metadata(key):
        raw = chapter.get(key, [])
        if isinstance(raw, str):
            raw = [raw]
        require(isinstance(raw, list), key)
        return ", ".join(string(s, key) for s in raw)

    num = number(chapter.get("number"), "number")
    vol = number(chapter.get("volume", 1), "volume")
    title = string(chapter.get("title"), "title")
    if opt["4.2"] == "B":
        title = string(chapter["title_en"], "title_en") if chapter.get("title_en") else missing("4.2B","title_en")
    if opt["4.2"] == "C":
        original = chapter.get("title_original")
        title += " (" + (string(original,"title_original") if original else missing("4.2C","title_original")) + ")"
    require(title.isprintable(), "title")
    fields = dict(number=num, volume=vol, title=title)
    patterns = {"A":"{number}.md", "B":"{number} - {title}.md", "C":"V{volume}-C{number}.md",
                "D":details.get("4.4")}
    name = filename(patterns[opt["4.4"]], fields)
    headers = {"A":"# {title}", "B":"# V{volume} · C{number} — {title}",
               "C":"# V{volume} · C{number} — {title}\n\n**Fontes** — {sources}\n\n**Créditos** — {credits}",
               "D":details.get("4.3")}
    form = headers[opt["4.3"]]
    for key in ("sources","credits"):
        if "{"+key+"}" in form:
            fields[key] = metadata(key) or missing("4.3"+opt["4.3"],key)
    if "volume" not in chapter:
        if "{volume}" in form:
            checks.append("4.3 · volume")
        if "{volume}" in patterns[opt["4.4"]]:
            checks.append("4.4 · volume")
    header = template(form, fields, "4.3")

    breaks = False
    last_kind = None
    for i, block in enumerate(blocks, 1):
        where = "blocks."+str(i)
        require(isinstance(block, dict), where)
        kind = block.get("kind","narration")
        require(kind in ("narration","dialogue","thought","sfx","heading","break","image"), where+" kind")
        speaker = string(block.get("speaker","???"), where+" speaker")
        require(speaker.isprintable(), where+" speaker")
        if kind == "image":
            content = image(block)
        elif kind == "break":
            content = string(block.get("text","* * *"), where)
        else:
            raw = block.get("text")
            if kind == "sfx":
                if "variants" in block:
                    raw = {"question":"3.3","variants":block["variants"]}
                elif isinstance(raw, str) and opt["3.3"] != "A":
                    checks.append(f"3.3 · {where} variants")
            content = string(wording(raw, where, speaker), where)
            if kind == "dialogue":
                style = {"A":"— {text}","B":"“{text}”","C":"「{text}」",
                         "D":"{speaker}: [{text}]","E":details.get("3.1")}[opt["3.1"]]
            elif kind == "thought":
                style = {"A":block.get("original_wrap","{text}"), "B":"*{text}*",
                         "C":"“{text}”", "D":details.get("3.2")}[opt["3.2"]]
            else:
                style = None
            if kind in ("dialogue","thought"):
                code = "3.1" if kind == "dialogue" else "3.2"
                if speaker == "???" and "{speaker}" in string(style,code):
                    # A concealed identity is deliberate only with a recorded source cue.
                    evidence = block.get("speaker_evidence")
                    concealed = (kind == "dialogue" and block.get("speaker") == "???"
                                 and block.get("speaker_status") == "narrative_anonymity"
                                 and isinstance(evidence, str) and evidence.strip())
                    if not concealed:
                        checks.append(f"{code} · {where} speaker")
                content = template(style, dict(text=content, speaker=speaker), code, True)
            if kind == "heading":
                content = "## "+content
        join = block.get("join",[])
        require(isinstance(join, list) and all(v in ("B","C") for v in join), "4.1 join")
        if "join" in block:
            breaks = True
        if opt["4.1"] in join:
            require(body and last_kind not in ("break","image","heading") and
                    kind not in ("break","image","heading"), "4.1 boundary")
            body[-1] += " "+content
        else:
            body.append(content)
        last_kind = kind
    if opt["4.1"] != "A" and not breaks:
        checks.append("4.1 · 4.1"+opt["4.1"]+" · join")
    if opt["1.1"] == "D" and not any(v["question"]=="1.1" for v in selections):
        checks.append("1.1 · 1.1D · variants")
    if opt["3.4"] == "C" and not chars:
        checks.append("3.4 · 3.4C · characters")
    footnotes = ["[^n"+str(n["id"])+"]: "+n["text"].replace("\n","\n    ") for n in notes]
    markdown = "\n\n".join([header,*body,*footnotes])+"\n"
    return dict(markdown=markdown, filename=name, checks=checks, notes=notes, title=title,
                settings=opt, selections=selections,
                instructions={k:details[k] for k,c in CUSTOM.items() if opt[k]==c})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("request", type=Path, help="UTF-8 JSON with choices, details and chapter")
    args = parser.parse_args()
    try:
        data = json.loads(args.request.read_text(encoding="utf-8"))
        require(isinstance(data, dict), "request")
        result = render(data.get("choices", {}), data.get("details", {}), data["chapter"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["checks"]))


if __name__ == "__main__":
    import sys
    # Isolated Python ignores PYTHONUTF8 on redirected Windows streams.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    raise SystemExit(main())
