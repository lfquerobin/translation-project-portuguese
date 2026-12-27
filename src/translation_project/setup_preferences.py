"""Resolve a literary translation interview. No storage, networking or text inference."""
from pathlib import Path
import runpy


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _mapping(value, label):
    _check(isinstance(value, dict) and all(isinstance(k, str) for k in value), label)
    return value


def _text(value, key, limit=200):
    _check(isinstance(value, str) and 0 < len(value.strip()) <= limit and value.isprintable(), key)
    return value.strip()


def resolve(request: dict, project: dict, lang="pt") -> dict:
    if isinstance(project,dict) and isinstance(request,dict):
        conventions = _mapping(project.get("convencoes",{}),"convencoes")
        saved = _mapping(conventions.get("configuracao",{}),"configuracao").get("settings",{})
        groups = (saved,request.get("answers",{}),_mapping(request.get("import",{}),"import").get("keys",[]))
        if set(request) & {"manga","manga_profile","manga_details"} or any(
                str(k).startswith("mg:") for group in groups if isinstance(group,(list,dict)) for k in group):
            module = runpy.run_path(str(Path(__file__).with_name("manga_setup.py")))
            return module["resolve"](_base,request,project,lang)
    bridge = runpy.run_path(str(Path(__file__).with_name("novel_setup.py")))
    return bridge["resolve_novel"](_base, request, project, lang)


def _base(request: dict, project: dict, lang='pt') -> dict:
    """Resolve one scope. The caller validates identity and chooses whether to persist."""
    c = runpy.run_path(str(Path(__file__).with_name("setup_catalog.py")))
    fields, visual, presets = c["FIELDS"], c["VISUAL"], c["PRESETS"]
    kinds = c["KINDS"].split()
    _check(lang in ("pt", "en"), "lang")
    en = int(lang == "en")

    def tr(pt, english):
        return (pt, english)[en]

    def normal(data, label):
        result = {}
        for key, value in _mapping(data, label).items():
            if key == "format":
                key, value = "formats", [value]
            _check(key in fields and key not in result, f"{label}.{key}")
            choices = fields[key][2]
            if key == "formats":
                _check(isinstance(value, list) and value and all(v in choices for v in value)
                       and len(set(value)) == len(value), f"{label}.formats")
                value = list(value)
            else:
                if key == "game_limit":
                    value = str(value)
                    _check(value.isascii() and value.isdigit() and len(value) <= 4, key)
                value = _text(value, key)
                if choices:
                    _check(value in choices, f"{label}.{key}")
                if key == "naming_pattern":
                    _check(not any(s in value for s in ("/", "\\", "..", ":")), key)
            result[key] = value
        return result

    _mapping(request, "request")
    _mapping(project, "project")
    allowed = {"work", "edition", "kind", "source", "scope", "profile", "review_profile", "description", "facts",
               "answers", "confirm", "import", "mode", "source_language", "target_language"}
    _check(not set(request) - allowed, "request: " + ", ".join(sorted(set(request) - allowed)))
    for name in ("work", "edition"):
        if name in request:
            _text(request[name], name, 500)
    description = request.get("description", "")
    _check(isinstance(description, str) and len(description) <= 20000, "description")
    mode = request.get("mode", "quick")
    scope = request.get("scope", "project")
    _check(mode in ("quick", "guided", "advanced"), "mode")
    _check(scope in ("project", "volume", "chapter", "page", "task"), "scope")
    conventions = _mapping(project.get("convencoes", {}), "convencoes")
    saved = _mapping(conventions.get("configuracao", {}), "configuracao")
    previous = normal(saved.get("settings", {}), "settings")
    origins = dict(_mapping(saved.get("origins", {}), "origins"))
    _check(set(origins) <= set(previous) and all(v in ("inferred", "confirmed", "default")
                                                for v in origins.values()), "origins")
    origins = {k: origins.get(k, "confirmed") for k in previous}
    delivery = _mapping(conventions.get("entrega", {}), "entrega")
    warnings, conflicts = [], []
    legacy = {}
    if "mode" in delivery:
        legacy["delivery"] = delivery["mode"]
    if "formats" in delivery:
        legacy["formats"] = delivery["formats"]
    for src, dst in (("idioma_destino", "target_language"), ("idioma_origem", "source_language")):
        if project.get(src):
            legacy[dst] = project[src]
    facts = normal(request.get("facts", {}), "facts")
    answers = normal(request.get("answers", {}), "answers")
    for key in ("kind", "source", "source_language", "target_language"):
        if key in request:
            value = normal({key: request[key]}, "request")[key]
            _check(key not in answers or answers[key] == value, key)
            answers[key] = value
    profile = request.get("profile", answers.get("kind", saved.get("profile", previous.get("kind", "custom"))))
    _check(profile in c["PROFILES"], "profile")
    if "profile" in request and profile in kinds and profile != "custom":
        _check(answers.get("kind", profile) == profile, "profile/kind")
        answers["kind"] = profile

    def conflict(keys, pt, english):
        conflicts.append(dict(keys=keys, message=tr(pt, english)))

    for key, value in normal(legacy, "project").items():
        if key in previous and previous[key] != value and origins[key] == "confirmed" and key not in answers:
            conflict([key], "As preferências registradas divergem.", "Saved preferences disagree.")
        previous[key], origins[key] = value, "confirmed"
    if "target_language" in legacy and "target_language" in answers:
        norm = lambda v: v.lower().replace("_", "-")
        if norm(legacy["target_language"]) != norm(answers["target_language"]):
            conflict(["target_language"], "O projeto usa outro idioma de destino. Confira a edição.",
                     "This project has a different target language. Check the edition.")
    imported = {}
    if "import" in request:
        item = _mapping(request["import"], "import")
        _check(set(item) == {"settings", "keys"}, "import")
        data, keys = _mapping(item["settings"], "import.settings"), item["keys"]
        _check(isinstance(keys, list) and keys and all(isinstance(k, str) and k in data for k in keys)
               and len(set(keys)) == len(keys), "import.keys")
        _check(not set(keys) & {"source","relay","author","repository"}, "work-specific import")
        imported = normal({k: data[k] for k in keys}, "import")
    values = dict(previous)
    provenance = {key: "saved" for key in previous}
    for source in (imported, facts):
        for key, value in source.items():
            if origins.get(key) == "confirmed":
                if value != values[key] and key not in answers:
                    warnings.append(tr(f"Preferência confirmada mantida em {key}.",
                                       f"Kept confirmed preference for {key}."))
                continue
            values[key], origins[key] = value, "inferred"
            provenance[key] = "imported" if source is imported else "inferred"
    if description.strip() and not (facts or answers):
        warnings.append(tr("Extraia os dados da descrição em facts e as escolhas explícitas em answers.",
                           "Extract clues into facts and explicit choices into answers."))
    for key, value in answers.items():
        values[key], origins[key] = value, "confirmed"
        provenance[key] = "explicit"

    kind, output = values.get("kind"), values.get("delivery")
    is_visual = kind in visual
    localized = is_visual and output in ("localized", "both")
    art = {"psd","ora","svg"}
    selected = dict(presets.get(kind, {}))
    selected.update(presets.get(profile, {}))
    if localized and art.intersection(values.get("formats", [])):
        selected["layers"] = "editable"
    if not en:
        selected["target_language"] = "pt-BR"
    if not localized and selected.get("dialogue") == "balloons":
        selected.pop("dialogue")
    if is_visual and output == "text":
        selected["layout"] = "simple"
    if kind == "subtitles" and output == "text":
        selected["timing"] = "transcript"
    if output == "original":
        selected["formats"] = ["html"]
    visual_fields = {"sfx", "scenario", "restoration", "lettering", "fonts", "font_family", "layers", "resolution"}
    active = set(fields)
    game = kind in ("game", "visual_novel")
    if not game:
        active.discard("game_limit")
    roles = ("translator", "semantic_reviewer", "literary_reviewer")
    menu, fixed = c["review_preset"](request, project, values, selected, roles, tr)
    for key, value in fixed.items():
        values[key] = value
        explicit = "review_profile" in request
        origins[key] = "confirmed" if explicit else "default"
        provenance[key] = "explicit" if explicit else "default"
    hybrid = values.get("review") == "hybrid"
    if hybrid:
        selected["agents"] = "parallel"
    else:
        active.difference_update((*roles, "review_intensity", "post_edit"))
        if answers.get("post_edit") in ("v6", "v7", "v8", "v9", "v10", "v11", "v12", "v11plus", "v11c"):
            conflict(["review"], "V6, V7, V8, V9, V10, V11, V12, V11plus e V11c exigem revisão híbrida.", "V6, V7, V8, V9, V10, V11, V12, V11plus and V11c require hybrid review.")
    if not localized:
        active.discard("uncertain_art")
    if is_visual and output != "document":
        active -= {"paragraphs","illustrations","headers"}
    if kind in ("essay","document","subtitles","poetry"):
        active.discard("thoughts")
    if kind == "subtitles":
        active -= {"paragraphs","illustrations","headers"}
    if not is_visual:
        active.discard("reading_order")
    if not localized:
        active -= visual_fields
    if kind != "subtitles":
        active.discard("timing")
    if kind != "poetry":
        active.discard("verse")
    if kind in ("essay", "document", "subtitles"):
        active.discard("dialogue")
    if kind in ("essay", "document"):
        active.discard("honorifics")
    if values.get("fonts") not in ("supplied", "licensed"):
        active.discard("font_family")
    if values.get("naming") != "custom":
        active.discard("naming_pattern")
    if not kind:
        active &= {"kind", "source_language", "target_language", "source", "delivery", "formats"}
    if output == "text":
        active.discard("layout")
    for key in list(values):
        if key not in active:
            if key in answers:
                warnings.append(tr(f"Escolha fora do escopo omitida em {key}.",
                                   f"Omitted out-of-scope preference for {key}."))
            del values[key], origins[key]
    for key, (_, _, _, default, _) in fields.items():
        if key in active and (key not in values or origins[key] == "default"):
            value = selected.get(key, default)
            if value is not None:
                values[key], origins[key] = value, "default"
                provenance[key] = "default"
            else:
                values.pop(key, None)
                origins.pop(key, None)

    confirm = request.get("confirm", [])
    if confirm is True:
        confirm = list(values)
    if confirm is False:
        confirm = []
    _check(isinstance(confirm, list) and all(isinstance(k, str) and k in values for k in confirm), "confirm")
    for key in confirm:
        origins[key] = "confirmed"

    if output in ("original", "localized", "both") and kind and not is_visual:
        conflict(["delivery", "kind"], "O modo de imagem exige uma obra visual.",
                 "Image delivery requires a visual work.")
    if output == "document" and is_visual and kind != "illustrated":
        conflict(["delivery"], "Escolha uma apresentação para as páginas.", "Choose a presentation for the pages.")
    if output in ("original", "localized", "both") and delivery.get("method", "local") != "local":
        conflict(["delivery"], "O método registrado exige outra ferramenta.", "The saved method requires another tool.")
    formats = values.get("formats", [])
    options = fields["formats"][2]
    if output in ("localized", "original", "both"):
        options = (["html"] if output != "localized" else []) + (
            ["png", "cbz", "pdf", "epub", *sorted(art)] if output != "original" else [])
    elif output == "text":
        options = ["chat", "txt", "md", "docx", "html", "pdf", "epub", "odt", "rtf"]
    elif output == "document":
        options = [v for v in options if v not in ("chat", "png", "cbz", *art)]
    options, timed = c["filter_formats"](options, kind, game, output)
    if art.intersection(formats) and values.get("layers")=="flat":
        conflict(["formats","layers"],"Ative camadas.","Enable layers.")
    if formats and (not set(formats) <= set(options) or
                    output == "both" and ("html" not in formats or len(formats) < 2)):
        conflict(["formats", "delivery"], "Os formatos não atendem à apresentação escolhida.",
                 "The formats do not cover the selected presentation.")
    if values.get("timing") == "preserve" and formats and not set(formats) & set(timed):
        conflict(["formats", "timing"], "Preservar tempos requer legendas temporizadas.",
                 "Preserving timing requires a timed subtitle file.")
    if "dialogue" in values and values["dialogue"] == "balloons" and not localized:
        if "dialogue" in answers:
            conflict(["dialogue"], "Balões exigem páginas localizadas.", "Balloons require localized pages.")
        else:
            values["dialogue"], origins["dialogue"], provenance["dialogue"] = "source", "default", "default"
    if values.get("restoration") == "none":
        for key in ("sfx", "scenario"):
            if values.get(key) == "replace":
                conflict([key, "restoration"], "A substituição na arte exige restaurar o fundo.",
                         "Replacement in the artwork requires restoring the background.")

    required = {"kind", "source_language", "target_language", "delivery", "formats"}
    if values.get("naming") == "custom":
        required.add("naming_pattern")
    if values.get("fonts") == "supplied":
        required.add("font_family")
    if kind and hybrid:
        required.update((*roles, "review_intensity", "review"))
        if values.get("post_edit") in ("v6", "v7", "v8", "v9", "v10", "v11", "v12", "v11plus", "v11c"):
            required.add("post_edit")
        if values.get("agents") != "parallel":
            conflict(["agents"], "A V4 exige agentes em paralelo.", "V4 requires parallel agents.")
        assigned = [values[k].casefold() for k in roles if k in values]
        if len(set(assigned)) != len(assigned):
            conflict(list(roles), "Escolha três agentes distintos.", "Choose three distinct agents.")
    if values.get("agents") in ("parallel", "assisted"):
        required.add("agents")
    if values.get("restoration") == "manual":
        required.add("restoration")
    blocked = {k for k in required if origins.get(k) != "confirmed"}
    if not en and origins.get("target_language") == "default":
        blocked.discard("target_language")
    if output == "original" and formats == ["html"] and origins.get("formats") == "default":
        blocked.discard("formats")
    if fixed:
        blocked -= {k for k in (*roles, *fixed, "review_intensity") if origins.get(k) == "default"}
    blocked.update(k for problem in conflicts for k in problem["keys"])
    pending = [k for k in fields if k in blocked]
    def label(key, v):
        if not fields[key][2]:
            return v
        if key == "delivery":
            if v == "original":
                return tr("Original com tradução ao lado", "Original with adjacent translation")
            if v == "both":
                return tr("Páginas traduzidas e original com tradução", "Localized pages and original with translation")
        if key == "notes" and v == "inline":
            return tr("No texto", "In the text")
        if key == "review" and v != "final":
            return tr("Final e ", "Final and ") + c["LABELS"][v][en].lower()
        return c["LABELS"].get(v, [v.upper() if key == "formats" else v.capitalize()]*2)[en]

    questions = []
    levels = ("quick", "guided", "advanced")
    for key in pending + [k for k in fields if k not in blocked]:
        pt, english, choices, _, level = fields[key]
        if key in required and key not in blocked and (mode == "quick" or key == "formats"):
            continue
        if key not in active or (key not in blocked and
            (origins.get(key) == "confirmed" or levels.index(level) > levels.index(mode))):
            continue
        if not kind and key not in ("kind", "source_language", "target_language"):
            continue
        if key == "formats" and not output:
            continue
        if fixed and mode != "advanced" and key in fixed and key not in blocked:
            continue
        if key == "post_edit" and mode != "advanced" and request.get("review_profile") != "custom":
            choices = [v for v in choices if v in ("v11plus", "v11c") or v == values.get(key)]
        if key == "formats":
            choices = options
        if key == "delivery":
            choices = ["text"]
            if is_visual:
                choices += ["localized", "original", "both"]
            if not is_visual or kind == "illustrated":
                choices.append("document")
        labels = {v: label(key, v) for v in choices}
        questions.append(dict(key=key, prompt=tr(pt, english), options=choices, labels=labels,
                              required=key in blocked, multiple=key == "formats", suggestion=values.get(key)))
    states = {"confirmed": tr("Confirmado", "Confirmed"), "inferred": tr("Inferido", "Inferred"),
              "default": tr("Padrão", "Default")}
    preset = label("kind", profile)
    reach = label("units", scope)
    titles = c["TITLES"]
    lines = [tr(f"Perfil {preset} · Escopo {reach}", f"Profile {preset} · Scope {reach}")]
    if kind and menu["suggestion"] != "custom":
        lines.append(tr("Perfil de revisão — ", "Review profile — ") + menu["labels"][menu["suggestion"]])
    for origin, heading in states.items():
        pairs = []
        for key in fields:
            if origins.get(key) == origin:
                parts = values[key] if isinstance(values[key], list) else [values[key]]
                value = ", ".join(label(key, v) for v in parts)
                pairs.append(f"- {titles[key][en]} — {value}")
        if pairs:
            lines.extend([heading, *pairs])
    if pending:
        lines.append(tr("Em aberto — ", "Pending — ") + ", ".join(titles[k][en] for k in pending))
    lines.extend(v["message"] for v in conflicts)
    return dict(kind=kind, review_menu=menu, profile=profile, scope=scope, mode=mode, settings=values, origins=origins,
                provenance={k:provenance[k] for k in values},
                pending=pending, questions=questions, summary="\n".join(lines), conflicts=conflicts,
                warnings=warnings)


if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__).parse_args()
