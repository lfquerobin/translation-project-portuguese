"""Manga groups 1–4. Select reviewed wording and prepare native lettering fields."""

import unicodedata
import math
import re


def _question(pt, en, *options):
    return pt, en, "A", [tuple(row.split("|")) for row in options]


CATALOG = {
    "1.1": _question("Abordagem editorial", "Editorial approach",
        "natural|Natural|Natural", "faithful|Próxima ao original|Close to source",
        "literary|Literária|Literary", "concise|Concisa|Concise", "editorial|Padrão da editora|Publisher style"),
    "1.2": _question("Naturalidade e registro", "Language register",
        "source|Acompanhar o original|Follow the source", "formal|Formal|Formal", "informal|Informal|Informal",
        "neutral|Neutro|Neutral", "period|De época|Period"),
    "1.3": _question("Voz dos personagens", "Character voices",
        "character|Preservar marcas individuais|Keep individual speech patterns",
        "shared|Uniformizar o registro|Use a common register",
        "glossary|Seguir as fichas de voz aprovadas|Follow approved voice sheets"),
    "1.4": _question("Humor e trocadilhos", "Humor and wordplay",
        "preserve|Preservar a imagem original|Preserve the original image",
        "contextual|Recriar o duplo sentido no contexto|Recreate the double meaning in context",
        "adapt|Usar equivalente cultural|Use a cultural equivalent"),
    "1.5": _question("Condensação de falas", "Condensing dialogue",
        "full|Manter a fala integral|Keep full wording", "compact|Usar variante concisa|Use concise wording",
        "approved|Encurtar só com aprovação|Shorten only with approval"),
    "2.1": _question("Honoríficos", "Honorifics",
        "contextual|Decidir pelo contexto|Choose by context", "preserve|Preservar|Preserve", "adapt|Adaptar|Adapt"),
    "2.2": _question("Nomes próprios e ordem", "Names and name order",
        "preserve|Preservar grafia e ordem|Preserve spelling and order", "transliterate|Transliterar|Transliterate",
        "established|Usar a forma consagrada|Use established forms", "adapt|Adaptar grafia ou ordem|Adapt spelling or order"),
    "2.3": _question("Técnicas, poderes e organizações", "Techniques, powers and organizations",
        "preserve|Preservar|Preserve", "established|Usar a forma consagrada|Use established forms",
        "transliterate|Transliterar|Transliterate", "adapt|Adaptar|Adapt"),
    "2.4": _question("Referências culturais", "Cultural references",
        "preserve|Preservar|Preserve", "contextual|Contextualizar na fala|Explain in context", "adapt|Adaptar|Adapt"),
    "2.5": _question("Notas do tradutor", "Translator notes",
        "source|Somente as existentes|Existing notes only", "none|Omitir notas editoriais|Omit editorial notes",
        "inline|No texto|Inline", "separate|À parte|Separate", "footnotes|Rodapé|Footnotes", "endnotes|Fim|Endnotes"),
    "3.1": _question("Orientação do texto", "Lettering orientation",
        "sheet|Seguir a ficha|As specified", "horizontal|Horizontal|Horizontal",
        "clockwise|Girar 90° no sentido horário|Rotate 90° clockwise",
        "counterclockwise|Girar 90° no sentido anti-horário|Rotate 90° counterclockwise"),
    "3.2": _question("Distribuição entre balões", "Dialogue across balloons",
        "source|Preservar a divisão|Preserve the split", "rebalance|Usar nova divisão conferida|Use reviewed redistribution",
        "manual|Exigir divisão manual aprovada|Require approved manual split"),
    "3.3": _question("Pensamentos", "Thoughts",
        "source|Seguir a ficha|As specified", "italic|Itálico|Italic", "quotes|Aspas|Quotation marks"),
    "3.4": _question("Gritos, sussurros e hesitações", "Shouts, whispers and hesitations",
        "source|Seguir a ficha|As specified", "contrast|Reforçar o contraste|Emphasize contrast",
        "uniform|Uniformizar peso e escala|Uniform weight and scale"),
    "3.5": _question("Falas que não cabem", "Overflowing dialogue",
        "fit|Tentar ajuste dentro dos limites|Fit within limits",
        "compact|Usar alternativa curta conferida|Use reviewed shorter wording",
        "ask|Parar para decidir|Stop and ask"),
    "4.1": _question("Família tipográfica principal", "Main typeface",
        "system|Sistema ou ficha|System or sheet", "licensed|Licenciada|Licensed", "supplied|Arquivo fornecido|Supplied file"),
    "4.2": _question("Fontes por personagem", "Typefaces by speaker",
        "sheet|Seguir a ficha|As specified", "uniform|Ignorar fontes individuais|Ignore speaker-specific fonts",
        "custom|Definir por personagem|Map speakers to fonts"),
    "4.3": _question("Fontes por tipo de fala", "Typefaces by role",
        "sheet|Seguir a ficha|As specified", "uniform|Usar família principal|Use main family",
        "custom|Definir por função|Map roles to fonts"),
    "4.4": _question("Maiúsculas e minúsculas", "Letter case",
        "sheet|Seguir a ficha|As specified", "upper|Maiúsculas|Uppercase", "mixed|Caixa do texto entregue|As written"),
    "4.5": _question("Corpo mínimo e máximo", "Minimum and maximum type size",
        "sheet|Seguir a ficha|As specified", "readable|De 16 a 28 px|16 to 28 px", "custom|Definir limites em px|Custom pixel limits"),
    "4.6": _question("Margens e entrelinhas", "Padding and leading",
        "sheet|Seguir a ficha|As specified", "compact|Compactas|Compact", "airy|Espaçosas|Airy",
        "custom|Definir margens e entrelinhas|Custom padding and leading"),
}

PROFILES = {
    "preserve": {"1.1":"B", "2.1":"B"},
    "balanced": {},
    "professional": {"1.1":"E", "1.3":"C", "1.4":"B", "2.2":"C", "2.3":"B", "3.4":"B"},
    "full": {"1.4":"B", "2.3":"D", "2.4":"B"},
    "bilingual": {"1.1":"B", "2.1":"B", "2.5":"D"},
    "custom": {},
}

_ROLES = {"dialogue", "thought", "shout", "whisper", "hesitation", "narration", "aside", "caption", "radio", "chant"}


def _require(test, hint):
    if not test:
        raise ValueError(hint)


def _font(family):
    _require(isinstance(family, str) and family.strip() and not re.search(r'["\\\x00-\x1f]', family), "font")
    return family.strip()


def _text(value):
    _require(isinstance(value, str) and any(not c.isspace() and unicodedata.category(c) != "Cf" for c in value) and not re.search(r'[\x00-\x1f]', value), "text")
    return value


def _details(values, details):
    out = {}
    for key in ("4.1","4.2","4.3","4.5","4.6"):
        choice = values[key]
        if choice not in ("custom", "licensed", "supplied"):
            continue
        data = details.get(key)
        _require(data, key + " details")
        if key == "4.1":
            out[key] = _font(data.get("family") if isinstance(data, dict) else data)
        elif key in ("4.2","4.3"):
            _require(isinstance(data, dict) and all(isinstance(k, str) and k.strip() for k in data), key)
            _require(key != "4.3" or set(data) <= _ROLES, key + " roles")
            out[key] = {k:_font(v) for k,v in data.items()}
        elif key == "4.5":
            _require(isinstance(data,dict) and set(data)=={"min","size"} and
                     all(type(x) is int for x in data.values()) and 6 <= data["min"] <= data["size"] <= 512, key)
            out[key] = data
        else:
            _require(isinstance(data,dict) and set(data)=={"padding","leading"} and
                     all(type(x) in (int,float) and math.isfinite(x) for x in data.values()) and
                     0 <= data["padding"] < .5 and .9 <= data["leading"] <= 2, key)
            out[key] = data
    return out


def _letter(key, values):
    return next(chr(65+i) for i,opt in enumerate(CATALOG[key][3]) if opt[0] == values[key])


def _wording(region, values, report, at):
    """Resolve only the alternatives a translator actually marked in this bubble."""
    def stop(key, why):
        report["blockers"].append(f"{key} {at} {why}")

    if "segments" in region:
        parts = region["segments"]
        _require(isinstance(parts,list) and parts, at+" segments")
        text = []
        for item in parts:
            if isinstance(item,str):
                text.append(item)
                continue
            _require(isinstance(item,dict), at+" segment")
            key = item.get("question")
            _require(isinstance(key,str) and key in CATALOG and (key < "2.5" or key == "3.2"), at+" question")
            variants = item.get("variants")
            _require(isinstance(variants,dict), at+" variants")
            letter = _letter(key, values)
            if letter not in variants:
                stop(key, "missing variant "+letter)
                return
            if values[key] in ("approved","manual","glossary","established") and item.get("approved") is not True:
                stop(key, "approval required")
                return
            text.append("" if variants[letter] == "" else _text(variants[letter]))
        result = _text("".join(text))
    else:
        result = _text(region.get("text"))

    if region.get("overflow") is True:
        policy = values["3.5"]
        if policy == "ask":
            stop("3.5", "overflow requires a decision")
        elif policy == "compact":
            compact = region.get("compact")
            if (not isinstance(compact,dict) or compact.get("approved") is not True
                    or compact.get("from") != result or not compact.get("text")):
                stop("3.5", "review the shorter wording against this text")
            else:
                result = _text(compact["text"])
        else:
            report["review"].append("3.5 "+at+" inspect fitted size and clipping")

    if region.get("role") == "thought" and values["3.3"] == "quotes":
        if not (result.startswith("“") and result.endswith("”")):
            result = "“"+result+"”"
    note = region.get("translatorNote")
    if note is not None:
        _require(isinstance(note,dict), at+" translatorNote")
        mode = values["2.5"]
        if mode == "inline":
            result += " ("+_text(note.get("text"))+")"
        elif mode != "none" and (mode != "source" or note.get("existing") is True):
            notes = report.setdefault("notes", [])
            notes.append(dict(at=at, text=_text(note.get("text")), placement=mode))
            if mode in ("footnotes","endnotes"):
                result += " ["+str(len(notes))+"]"
    if result != region.get("text"):
        region["text"] = result
        region.pop("lines", None)
        report["changes"].append("1–3 "+at+" wording")


def _style(book, region, values, options, changed_roles):
    role = region.get("role","dialogue")
    speaker = region.get("speaker")
    if values["3.1"] != "sheet":
        region["angle"] = {"horizontal":0,"clockwise":90,"counterclockwise":-90}[values["3.1"]]
    if values["4.4"] != "sheet":
        region["caps"] = values["4.4"] == "upper"
    if values["4.5"] != "sheet":
        region.update(options.get("4.5", {"min":16, "size":28}))

    # layout.mjs reads leading and weight from typography.roles, not from a box.
    overrides = {}
    if role == "thought" and values["3.3"] == "italic":
        overrides["italic"] = True
    if role in ("shout","whisper","hesitation") and values["3.4"] != "source":
        scale,weight = (1,600) if values["3.4"] == "uniform" else {
            "shout":(1.5,900),"whisper":(.75,300),"hesitation":(.85,400)}[role]
        overrides.update(scale=scale, weight=weight)
    if values["4.6"] != "sheet":
        spacing = options.get("4.6") or {
            "compact":{"padding":.04, "leading":1.0},
            "airy":{"padding":.11, "leading":1.25}}[values["4.6"]]
        region["padding"] = spacing["padding"]
        overrides["leading"] = spacing["leading"]

    font_change = ("4.1" in options or values["4.3"] == "uniform"
                   or (speaker and values["4.2"] == "uniform")
                   or speaker in options.get("4.2",{}) or role in options.get("4.3",{}))
    if not overrides and not font_change:
        return
    typo = book.get("typography", {})
    _require(isinstance(typo,dict), "embed typography before changing role styles")
    roles = typo.get("roles", {})
    people = typo.get("speakers", {})
    _require(isinstance(roles,dict) and isinstance(people,dict), "typography")
    entry = people.get(speaker,{})
    _require(isinstance(entry,dict), "typography.speakers")
    styles = entry.get("roles",{}) if entry.get("approved") is True else {}
    _require(isinstance(styles,dict) and isinstance(styles.get(role,{}),dict)
             and isinstance(roles.get(role,{}),dict), "typography.roles")
    if overrides:
        if any(roles.get(role,{}).get(k) != v for k,v in overrides.items()):
            changed_roles.add(role)
            book.setdefault("typography",{}).setdefault("roles",{}).setdefault(role,{}).update(overrides)
        if role in styles:
            # An approved speaker style can override the new role. Never rewrite that approval.
            if any(k in styles[role] and styles[role][k] != v for k,v in overrides.items()):
                raise ValueError("conflict with approved speaker style: "+str(speaker)+" "+role)

    if font_change:
        default = options.get("4.1", book.get("font"))
        family = options.get("4.2",{}).get(speaker)
        if not family and values["4.2"] == "sheet":
            family = styles.get(role,{}).get("font")
        if not family:
            family = options.get("4.3",{}).get(role)
        if not family and values["4.3"] == "sheet" and "4.1" not in options:
            family = book.get("fonts",{}).get(role) or roles.get(role,{}).get("font")
        family = family or default
        _require(family, "set a base family for this override")
        region["font"] = _font(family)


def apply(book, values, details, report):
    """Called on a working copy. A blocked sheet cannot be approved for delivery."""
    options = _details(values,details)
    if "4.1" in options:
        typo = book.get("typography",{})
        _require(isinstance(typo,dict) and isinstance(typo.get("manifest",[]),list),"4.1 manifest")
        family = options["4.1"]
        entry = next((t for t in typo.get("manifest",[]) if isinstance(t,dict) and t.get("family")==family),{})
        if not isinstance(entry.get("license"),str) or not entry["license"].strip():
            report["blockers"].append("4.1 missing license for "+family)
        elif values["4.1"] == "supplied" and not (isinstance(entry.get("file"),str)
                and entry["file"].lower().endswith((".ttf",".otf"))
                and re.fullmatch("[0-9a-fA-F]{64}",str(entry.get("sha256","")))):
            report["blockers"].append("4.1 missing font file or hash for "+family)

    changed_roles = set()
    instructions = [k for k in CATALOG if (k < "2.5" or k == "3.2") and _letter(k,values) != "A"]
    if instructions:
        report["editorial"] = {k:values[k] for k in instructions}
    unmarked = []
    for pi,page in enumerate(book["pages"],1):
        for ri,r in enumerate(page.get("regions",[]),1):
            if r.get("unchanged") or r.get("keep") or r.get("effect") or r.get("role","dialogue") not in _ROLES:
                continue
            at = f"p{pi}.r{ri}"
            if "text" not in r and "segments" not in r:
                continue
            if instructions and "segments" not in r:
                unmarked.append(at)
            before = dict(r)
            _wording(r,values,report,at)
            _style(book,r,values,options,changed_roles)
            if before != r or r.get("role","dialogue") in changed_roles:
                report["changes"].append("1–4 "+at+" recheck fit")
                if r.get("approved") is True or r.get("locked") is True:
                    report["blockers"].append("1–4 "+at+" approved or locked region")
    if unmarked:
        report["tasks"].append(", ".join(instructions)+" review unmarked text at "+", ".join(unmarked))
