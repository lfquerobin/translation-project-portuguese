"""Conservative manga art policies. Geometry and cleanup always require source evidence."""
from copy import deepcopy
import re


def question(pt, en, default, rows):
    return pt, en, default, [tuple(row.split('|')) for row in rows]


SHEET = "sheet|Respeitar a ficha|Follow the sheet"
KEEP = "preserve|Preservar|Preserve"
INLINE = "inline|Traduzir ao lado na arte|Place next to source in the artwork"
REVIEW = "review|Revisar antes de compor|Review before composition"
SIGNS = ["selective|Caso a caso|Case by case", "replace|Substituir|Replace", INLINE, KEEP]
GUARDS = [SHEET, "protect|Proteger áreas marcadas|Protect marked areas",
          "verify|Exigir mapa conferido|Require a verified map"]
CATALOG = {
    "5.1": question("Tradução de onomatopeias", "Sound effects", "C", [
        KEEP, INLINE, "safe|Substituir quando seguro|Replace where safe",
        "replace|Substituir na arte sem legendas|Replace in artwork without captions",
        "selective|Decidir por ocorrência|Decide per occurrence",
        "custom|Mapa personalizado|Custom map"]),
    "5.2": question("Tinta original do efeito", "Original lettering", "A", [
        "auto|Conforme o método|Follow method", "keep|Manter|Keep", "remove|Exigir remoção|Require removal"]),
    "5.3": question("Legendas externas", "External captions", "A", [
        "forbid|Proibir|Forbid", "allow|Permitir quando marcadas|Allow if marked"]),
    "5.4": question("Estilo do efeito", "Effect style", "A", [
        "source|Preservar o estilo preparado|Keep prepared style",
        "uniform|Uniformizar pela fonte da obra|Use the work font",
        "adaptive|Ajustar peso à intensidade|Adapt weight to intensity"]),
    "5.5": question("Geometria das letras", "Lettering geometry", "A", [
        "sheet|Manter ângulo, curva e perspectiva|Keep angle, curve and perspective",
        "flat|Horizontal sem deformação|Flat horizontal", "rotation|Só rotação|Rotation only"]),
    "5.6": question("Acabamento do efeito", "Effect finish", "A", [
        SHEET, "plain|Sem contorno|No outline", "outline|Contorno simples|Single outline",
        "double|Contorno duplo|Double outline"]),
    "5.7": question("Efeitos complexos", "Complex effects", "A", [
        REVIEW, KEEP, INLINE, "manual|Exigir composição manual conferida|Require verified manual composition"]),
    "6.1": question("Placas e cartazes", "Signs and posters", "A", SIGNS),
    "6.2": question("Objetos e roupas", "Objects and clothing", "A", SIGNS),
    "6.3": question("Manuscritos e ornamentos", "Handwriting and decorations", "A", SIGNS),
    "6.4": question("Texto parcialmente oculto", "Partially hidden text", "A", [
        REVIEW, KEEP, "visible|Só trecho visível conferido|Verified visible fragment only"]),
    "7.1": question("Limite da restauração", "Restoration limit", "B", [
        "none|Nenhuma|None", "conservative|Conservadora|Conservative",
        "structural|Estrutural|Structural", "manual|Manual conferida|Verified manual"]),
    "7.2": question("Reconstrução de fundos", "Background repair", "A", [
        SHEET, "solid|Cor uniforme amostrada|Sampled flat color", "gradient|Degradê|Gradient",
        "patch|Amostra próxima|Nearby patch"]),
    "7.3": question("Retículas", "Screen tones", "A", [
        SHEET, "protect|Proteger sem reconstruir|Protect without reconstruction",
        "tone|Reconstruir por amostra|Reconstruct from sample"]),
    "7.4": question("Linhas e contornos", "Lines and edges", "A", [
        SHEET, "protect|Proteger sem reconstruir|Protect without reconstruction",
        "lines|Reconectar extremidades|Reconnect ends"]),
    "7.5": question("Texturas e degradês", "Textures and gradients", "A", [
        SHEET, "gradient|Interpolar degradê|Interpolate gradient", "patch|Usar textura próxima|Use nearby texture"]),
    "7.6": question("Geração de imagem", "Image generation", "A", [
        "off|Desativar|Off", "ask|Solicitar autorização separada|Require separate permission"]),
    "8.1": question("Personagens e rostos", "Characters and faces", "A", GUARDS),
    "8.2": question("Traços originais", "Original strokes", "A", GUARDS),
    "8.3": question("Tolerância a alterações", "Change tolerance", "A", [
        "authorized|Áreas autorizadas|Authorized areas",
        "tight|Exigir máscaras estritas conferidas|Require verified tight masks",
        "locked|Bloquear alterações|Lock all changes"]),
    "8.4": question("Risco para a arte", "Artwork at risk", "A", [
        REVIEW, "ask|Pedir decisão|Ask for a decision", KEEP]),
}
PROFILES = {
    "preserve": {"5.1":"A", "6.1":"D", "6.2":"D", "6.3":"D", "8.4":"C"},
    "balanced": {},
    "professional": {"5.4":"C", "7.1":"C", "8.1":"B", "8.2":"B"},
    "full": {"5.1":"D", "5.2":"C", "6.1":"B", "6.2":"B", "6.3":"B",
             "7.1":"C", "8.1":"B", "8.2":"B"},
    "bilingual": {"5.1":"B", "5.2":"B", "6.1":"C", "6.2":"C", "6.3":"C"},
    "custom": {},
}
SIGN_KEYS = {"sign":"6.1", "poster":"6.1", "object":"6.2", "clothing":"6.2",
             "handwriting":"6.3", "decoration":"6.3"}
SURFACES = {"background":"7.2", "tone":"7.3", "lines":"7.4", "texture":"7.5", "gradient":"7.5"}


def _rect(box):
    return (isinstance(box, list) and len(box) == 4 and all(type(n) is int and n >= 0 for n in box)
            and min(box[2:]) > 0)


def _guard(page, box):
    if not _rect(box):
        raise ValueError("8 · rectangle")
    if box not in page.setdefault("protect", []):
        page["protect"].append(box)


def _style(parts, v, art, stop):
    for part in parts:
        if not isinstance(part, dict):
            raise ValueError("5 · part")
        if "path" in part and (v["5.4"] != "source" or v["5.5"] != "sheet"):
            stop("5.4/5.5 · manual path")
            continue
        if v["5.4"] == "uniform":
            for k in ("weight", "weights", "font", "italic"):
                part.pop(k, None)
        if v["5.4"] == "adaptive":
            if art.get("intensity", "normal") not in ("low","normal","high"):
                raise ValueError("5.4 · intensity")
            part.pop("weights", None)
            part["weight"] = {"low":400, "normal":700, "high":900}[art.get("intensity", "normal")]
        if v["5.5"] != "sheet":
            part.pop("curve", None)
            part.pop("perspective", None)
            if v["5.5"] == "flat":
                part["angle"] = 0
        if v["5.6"] != "sheet":
            part.pop("outer", None)
            part["outline"] = 0 if v["5.6"] == "plain" else 4
            if v["5.6"] == "double":
                if part.get("fit") == "inside":
                    stop("5.6 · double + inside")
                part["outer"] = {"color":"#000000", "width":2}


def _restore(r, art, v, stop):
    key = SURFACES.get(art.get("surface", "background"))
    if not key:
        raise ValueError("7 · surface")
    method = v[key]
    if method == "protect":
        stop(key+" · protected background")
    elif method != "sheet":
        data = {"method":method}
        if method in ("tone", "solid"):
            field = "tile" if method == "tone" else "color"
            sample = art.get(field, (r.get("restoration") or {}).get(field))
            if sample is None:
                stop(key+" · "+field)
                return
            data[field] = sample
        r["restoration"] = data
        r.pop("repair", None)
    if v["7.1"] == "conservative" and (r.get("restoration") or {}).get("method") == "lines":
        stop("7.1 · structural restoration required")


def apply(book, values, details, report):
    """Resolve prepared regions. Never fabricate a free area, an ink mask or a plate."""
    if book.get("delivery", {}).get("mode") == "original":
        return
    v = values
    policy = v["5.1"]
    custom = details.get("5.1", {}) if policy == "custom" else {}
    if not isinstance(custom, dict) or any(
        not isinstance(k, str) or not re.fullmatch(r"\*|[1-9]\d*\.[1-9]\d*", k)
        or choice not in ("replace","preserve","inline","safe") for k, choice in custom.items()
    ):
        raise ValueError("5.1 · map")
    strict = book.get("inArt") == "replace" or policy == "replace" or v["5.2"] == "remove"
    if strict:
        book["inArt"] = "replace"
    else:
        book["inArt"] = v["5.3"] == "forbid"
    seen = set()
    for i, page in enumerate(book["pages"], 1):
        for key, zones in (("8.1", "faceZones"), ("8.2", "lineZones")):
            if v[key] != "sheet":
                for box in page.get(zones, []):
                    _guard(page, box)
                if v[key] == "verify" and (zones not in page or page.get(zones+"Reviewed") is not True):
                    report["blockers"].append(f"{key} · {i} · {zones}")
        kept = []
        for j, region in enumerate(page["regions"], 1):
            addr = f"{i}.{j}"
            previous = len(report["blockers"])
            def record(kind, msg):
                report[kind].append(f"{msg} · {addr}")
            def stop(msg):
                record("blockers", msg)
            r = deepcopy(region)
            art = r.get("art", {})
            if not isinstance(art, dict):
                raise ValueError("5 · art")
            if r.get("unchanged") is True:
                kept.append(region)
                continue
            key = SIGN_KEYS.get(art.get("kind", r.get("role")))
            sfx = not key and r.get("role") == "effect"
            effect = r.get("effect")
            if effect is not None and not isinstance(effect, dict):
                raise ValueError("5 · effect")
            marked = "caption" if r.get("keep") else (effect or {}).get("mode","replace")
            if marked not in ("caption","replace","inline") or (effect is not None and marked == "caption"):
                raise ValueError("5.1 · effect.mode")
            mode = v[key] if key else policy if sfx else marked
            if sfx and mode == "custom":
                seen.add(addr)
                mode = custom.get(addr, custom.get("*"))
                if not mode:
                    stop("5.1 · missing map entry")
            if mode == "selective":
                mode = art.get("decision", marked if key else None)
                if mode not in ("inline", "replace", "preserve", "caption"):
                    stop("5.1 · decision")
            if mode == "safe":
                mode = marked
            if sfx:
                if v["5.2"] == "keep" and mode not in ("preserve","caption"):
                    mode = "inline"
                if art.get("complex") and mode != "preserve":
                    choice = v["5.7"]
                    if choice in ("preserve", "inline"):
                        mode = choice
                    elif art.get("manual" if choice == "manual" else "reviewed") is not True:
                        stop("5.7 · "+choice)
            if key and art.get("partial") and mode != "preserve":
                if v["6.4"] == "preserve":
                    mode = "preserve"
                elif v["6.4"] == "visible":
                    text = art.get("visibleText")
                    if not isinstance(text, str) or not text.strip():
                        stop("6.4 · visibleText")
                    else:
                        r["text"] = text
                elif art.get("reviewed") is not True:
                    stop("6.4 · occlusion")
            if art.get("risk") and mode != "preserve":
                if v["8.4"] == "preserve":
                    mode = "preserve"
                else:
                    stop("8.4 · "+v["8.4"])
                    record("tasks" if v["8.4"]=="ask" else "review", "8.4 · risk")
            if strict and mode in ("preserve","inline","caption"):
                stop("5.1/5.2 · strict replacement")
            if mode == "preserve":
                if len(report["blockers"]) != previous:
                    kept.append(region)
                    continue
                area = (effect or {}).get("area") or r.get("box")
                if area:
                    _guard(page, area)
                page.setdefault("retainedArt", []).append({"index":j,"region":region})
                record("changes", (key or "5.1")+" · retained")
                continue
            if art.get("generation"):
                stop("7.6 · generation disabled" if v["7.6"]=="off" else "7.6 · authorization required")
                if v["7.6"] == "ask":
                    record("tasks","7.6 · ask for authorization")
            if mode == "caption":
                if book["inArt"] or effect:
                    stop("5.3 · caption")
                r["keep"] = True
            else:
                if v["8.3"] == "locked":
                    stop("8.3 · locked")
                if v["8.3"] == "tight" and art.get("tight") is not True:
                    stop("8.3 · verify masks")
                if mode != marked:
                    alternatives = art.get("alternatives", {})
                    if not isinstance(alternatives, dict):
                        raise ValueError("5.1 · alternatives")
                    proposed = alternatives.get(mode)
                    if isinstance(proposed, dict) and proposed.get("mode","replace") == mode:
                        effect = r["effect"] = deepcopy(proposed)
                        r["role"] = "effect"
                        r.pop("keep", None)
                    else:
                        stop((key or "5.1")+" · prepare "+str(mode))
                if mode == "replace":
                    if v["7.1"] == "none":
                        stop("7.1 · erasure prohibited")
                    if v["7.1"] == "manual" and art.get("manual") is not True:
                        stop("7.1 · manual confirmation")
                    if not effect:
                        if not r.get("masks") or not r.get("box"):
                            stop("7.1 · missing masks")
                        _restore(r, art, v, stop)
                if effect is not None:
                    parts = effect.get("parts", [])
                    if not isinstance(parts, list) or not all(isinstance(p,dict) and isinstance(p.get("text"),str) for p in parts):
                        raise ValueError("5.1 · parts")
                    if not parts or not _rect(effect.get("area")) or ''.join(p["text"] for p in parts) != r.get("text"):
                        stop("5.1 · verify lettering")
                    if mode == "replace" and not effect.get("ink"):
                        stop("5.1 · missing ink")
                    if mode == "inline" and (effect.get("ink") or "patches" in effect or not isinstance(effect.get("reason"),str) or not effect["reason"].strip()):
                        stop("5.1 · inline area")
                    if sfx:
                        _style(parts, v, art, stop)
            if len(report["blockers"]) != previous:
                kept.append(region)
                continue
            if r != region:
                record("changes", (key or "5–8")+" · recheck")
            kept.append(r)
        page["regions"] = kept
    if set(custom) - seen - {"*"}:
        report["blockers"].append("5.1 · unknown region")
