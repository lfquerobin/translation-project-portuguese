"""Manga 9–12. Sheet controls and supplemental proof checks."""
from hashlib import sha256
import json
import re


def _q(pt, en, *options):
    return pt, en, "A", [tuple(row.split("|")) for row in options]


_SHEET = "source|Seguir a ficha|Follow the sheet"
_MEMORY = (_SHEET, "off|Desativar|Disable", "check|Conferir com a memória|Check against memory",
           "reuse|Completar lacunas aprovadas|Fill gaps from approved entries")
CATALOG = {
    "9.1": _q("Ordem de leitura", "Reading order", _SHEET,
              "rtl|Direita para esquerda|Right to left", "ltr|Esquerda para direita|Left to right",
              "vertical|Vertical de cima para baixo|Vertical top to bottom"),
    "9.2": _q("Centralização e alinhamento", "Centering and alignment", _SHEET,
              "center|Centro da caixa|Box center", "contour|Seguir contorno|Follow contour"),
    "9.3": _q("Quebras de linha", "Line breaks", _SHEET,
              "smart|Otimizar quebras livres|Optimize unpinned breaks", "manual|Exigir linhas definidas|Require explicit lines"),
    "9.4": _q("Ocupação máxima dos balões", "Maximum balloon occupancy", _SHEET,
              "airy|Até 18% de tinta|At most 18% ink", "compact|Até 29% de tinta|At most 29% ink"),
    "9.5": _q("Páginas duplas", "Double spreads", _SHEET,
              "whole|Exigir página inteira|Require full spread", "split|Exigir metades ordenadas|Require ordered halves"),
    "10.1": _q("Revisão visual complementar", "Additional visual review",
               "standard|Fluxo normal|Standard", "pages|Por página|Per page", "regions|Por região|Per region"),
    "10.2": _q("Revisão independente", "Independent review", "single|Revisão habitual|Regular review",
               "independent|Exigir segunda pessoa|Require a second person"),
    "10.3": _q("Detecção de texto original residual", "Residual source detection", "standard|Fluxo normal|Standard",
               "ocr|Exigir OCR japonês|Require Japanese OCR", "strict|OCR sem resíduo|No OCR residue"),
    "10.4": _q("Legibilidade e contraste", "Readability and contrast", "standard|Fluxo normal|Standard",
               "strict|16 px e até 1% de baixo contraste|16 px and at most 1% weak contrast",
               "custom|Definir limites|Set limits"),
    "10.5": _q("Regiões não resolvidas", "Unresolved regions", "block|Bloquear|Block",
               "ask|Solicitar decisão|Request decision", "review|Encaminhar para revisão|Queue for review"),
    "11.1": _q("Memória de tradução", "Translation memory", *_MEMORY),
    "11.2": _q("Memória tipográfica por personagem", "Character typeface memory", *_MEMORY),
    "11.3": _q("Dicionário de onomatopeias recorrentes", "Recurring sound dictionary", *_MEMORY),
    "11.4": _q("Reutilização de decisões visuais aprovadas", "Approved visual decisions", *_MEMORY),
    "12.1": _q("Formatos de entrega", "Delivery formats", _SHEET, "png|PNG|PNG", "cbz|CBZ|CBZ",
               "pdf|PDF|PDF", "epub|EPUB|EPUB", "html|Original HTML|Original HTML",
               "both|Original HTML e CBZ traduzido|Original HTML and localized CBZ",
               "psd|PSD|PSD", "ora|ORA|ORA", "svg|SVG|SVG"),
    "12.2": _q("Resolução e compressão", "Resolution and compression", "original|Preservar original|Keep original",
               "screen|Tela até 1920 px e 4 MiB|Screen up to 1920 px and 4 MiB",
               "print|Impressão PNG a partir de 2400 px|Print PNG from 2400 px"),
    "12.3": _q("Camadas editáveis", "Editable layers", _SHEET, "flat|Achatadas|Flat",
               "editable|Camadas básicas|Basic layers", "both|Camadas detalhadas|Detailed layers"),
    "12.4": _q("Comparativo antes e depois", "Before/after comparison",
               "internal|Prova interna|Internal proof", "pages|Por página|Per page", "regions|Por região|Per region"),
}

PROFILES = {"preserve":{"9.5":"B"}, "balanced":{}, "custom":{}, "bilingual":{"12.1":"G"},
            "professional":{"10.1":"C","10.2":"B","10.4":"B","12.3":"D","12.4":"C"},
            "full":{"10.1":"B","12.4":"B"}}


def _require(ok, hint):
    if not ok:
        raise ValueError(hint)


def _string(x):
    return isinstance(x, str) and x.strip() and not re.search(r'[\x00-\x1f]', x)


def _number(x, low, high):
    return type(x) in (int, float) and low <= x <= high


def _memory(book, r, v, details, report, at, only=None):
    refs = r.get("memoryRefs", {})
    _require(isinstance(refs, dict) and set(refs) <= {"11.1","11.2","11.3","11.4"}, at+" memoryRefs")
    for key, ref in refs.items():
        if only and key != only:
            continue
        mode = v[key]
        if mode in ("off","source"):
            continue
        _require(_string(ref), key+" ref")
        data = details.get(key, book.get("mangaMemory", {}).get(key, {}))
        _require(isinstance(data, dict), key+" entries")
        entry = data.get(ref)
        tag = key+" "+at+" "+ref
        if not (isinstance(entry, dict) and entry.get("approved") is True and
                _string(book.get("work")) and entry.get("work") == book["work"] and
                type(book.get("order")) is int and type(entry.get("order")) is int and
                0 <= entry["order"] < book["order"] and _string(r.get("context")) and
                entry.get("context") == r["context"]):
            report["blockers"].append(tag+" scope/approval")
            continue
        if key == "11.2":
            match = not r.get("effect") and _string(r.get("speaker")) and r["speaker"] == entry.get("speaker")
            match = match and r.get("role","dialogue") == entry.get("role","dialogue")
            fields = {"font":entry.get("font")}
            _require(_string(fields["font"]) and not re.search(r'["\\]', fields["font"]), tag+" font")
        else:
            match = _string(r.get("source")) and r["source"] == entry.get("source")
            if key == "11.4":
                match = match and not r.get("effect")
                fields = entry.get("style")
                _require(isinstance(fields, dict) and fields and set(fields) <= {"contour","oval"} and
                         all(type(x) is bool for x in fields.values()), tag+" style")
            else:
                match = match and bool(r.get("effect")) == (key == "11.3") and r.get("speaker") == entry.get("speaker")
                fields = {"text":entry.get("text")}
                _require(_string(fields["text"]), tag+" text")
        if not match:
            report["blockers"].append(tag+" context mismatch")
            continue
        for name, value in fields.items():
            if r.get(name) == value:
                continue
            if name not in r and mode == "reuse" and not (r.get("approved") or r.get("locked")) and not (name=="text" and r.get("lines")):
                r[name] = value
                report["changes"].append(tag+" "+name)
                report["review"].append(tag+" verify reuse")
            else:
                report["blockers"].append(tag+" reconcile "+name)


def prefill(book, values, details, report):
    """Make approved text available before running wording and art checks."""
    for i, page in enumerate(book["pages"],1):
        for j, r in enumerate(page.get("regions",[]),1):
            if "text" in r or "segments" in r or r.get("keep") or r.get("unchanged"):
                continue
            key = "11.3" if r.get("effect") else "11.1"
            if values[key]=="reuse" and r.get("memoryRefs"):
                _memory(book,r,values,details,report,f"{i:04}.{j}",key)


def _delivery(book, v):
    fmt = v["12.1"]
    if fmt != "source":
        d = book.setdefault("delivery", {})
        _require(isinstance(d,dict) and d.get("method","local")=="local", "12.1 local")
        formats = ["html","cbz"] if fmt=="both" else [fmt]
        d.update(method="local", mode={"both":"both","html":"original"}.get(fmt,"localized"), formats=formats)
        book.update(pdf="pdf" in formats, epub="epub" in formats)
    if fmt in ("psd", "ora", "svg"):
        _require(v["12.3"] != "flat", "12.3 layers")
        book["layers"] = True
    layers = v["12.3"]
    if layers != "source":
        book.update(layers=layers!="flat", layerDetail=layers=="both")


def apply(book, values, details, report):
    v = values
    for k, row in CATALOG.items():
        _require(v.get(k) in [x[0] for x in row[3]], k)
    _delivery(book, v)
    if v["9.1"] != "source":
        book["rtl"] = v["9.1"]=="rtl"
    old_smart = book.get("smart",False)
    if v["9.3"] == "smart":
        book["smart"] = True
    if v["10.3"] != "standard":
        config = details.get("10.3", book.get("ocr"))
        _require(isinstance(config,dict) and _string(config.get("dir")) and
                 type(config.get("horizontal",False)) is bool, "10.3 dir")
        book["ocr"] = dict(config)
    policy = {}
    if v["9.4"] != "source":
        policy["density"] = .18 if v["9.4"]=="airy" else .29
    if v["10.4"] != "standard":
        limits = {"size":16,"lowContrast":.01} if v["10.4"]=="strict" else details.get("10.4")
        _require(isinstance(limits,dict) and set(limits)=={"size","lowContrast"} and
                 _number(limits["size"],6,512) and _number(limits["lowContrast"],0,.02), "10.4 limits")
        policy["limits"] = dict(limits)
    for k in ("10.1","10.2","10.3","12.2","12.4"):
        if v[k] != CATALOG[k][3][0][0]:
            policy[k] = v[k]
    if policy:
        book["mangaProof"] = policy
        report["tasks"].append("9–12 verify layout and supplemental evidence")
    else:
        book.pop("mangaProof",None)
    for key in ("11.1","11.2","11.3","11.4"):
        if book.get("memory") and v[key]=="off":
            report["blockers"].append(key+" remove mixed native memory before disabling individual channels")
    spreads = {}
    for i, page in enumerate(book["pages"],1):
        if page.get("spread") and v["9.5"]!="source":
            spread = page["spread"]
            _require(_string(spread), "9.5 spread id")
            spreads.setdefault(spread,[]).append((i,page.get("side","whole")))
        y = -1
        for j, r in enumerate(page["regions"],1):
            at = f"{i:04}.{j}"
            if r.get("unresolved"):
                report["blockers"].append("10.5 "+at+" unresolved")
                if v["10.5"]=="ask":
                    report["tasks"].append("10.5 "+at+" request decision")
                if v["10.5"]=="review":
                    report["review"].append("10.5 "+at+" retry lettering")
            if v["9.1"]=="vertical":
                box = (r.get("effect") or {}).get("area") or r.get("box")
                if not (isinstance(box,list) and len(box)==4 and _number(box[1],y,10**8)):
                    report["blockers"].append("9.1 "+at+" vertical order")
                else:
                    y = box[1]
            if r.get("unchanged") or r.get("keep"):
                continue
            if v["9.3"]=="smart":
                r.setdefault("isolate",old_smart)
            if (r.get("effect") or {}).get("use") and v["11.4"]=="off":
                report["blockers"].append("11.4 "+at+" effect.use")
            if not r.get("effect"):
                if v["9.2"]!="source":
                    target = v["9.2"]=="contour"
                    if (target and r.get("repair")) or ((r.get("approved") or r.get("locked")) and r.get("contour",True)!=target):
                        report["blockers"].append("9.2 "+at+" alignment approval")
                    else:
                        r["contour"] = target
                if v["9.3"]=="manual":
                    lines = r.get("lines")
                    if not (isinstance(lines,list) and lines and all(_string(x) for x in lines)
                            and " ".join(lines)==r.get("text")):
                        report["blockers"].append("9.3 "+at+" manual lines")
            _memory(book,r,v,details,report,at)
    for spread, rows in spreads.items():
        expected = ["right","left"] if book.get("rtl",book.get("profile")=="manga") else ["left","right"]
        if v["9.5"]=="whole":
            expected = ["whole"]
        if [s for _,s in rows]!=expected or rows[-1][0]-rows[0][0]!=len(rows)-1:
            report["blockers"].append("9.5 "+spread+" require "+"/".join(expected))


def digest(layout):
    raw = json.dumps(layout,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
    return sha256(raw.encode()).hexdigest()


def inspect(book, layout, evidence, report):
    """Verify a native layout and additional reviewer attestations, never publish."""
    fail = report["blockers"].append
    policy = book.get("mangaProof", {})
    if not isinstance(layout,list) or len(layout)!=len(book["pages"]) or not layout:
        fail("10.1 incomplete layout")
        return
    if evidence is None:
        evidence = {}
    _require(isinstance(evidence,dict),"10.1 evidence")
    if {"10.1","10.2","12.2","12.4"} & policy.keys() and evidence.get("sha256") != digest(layout):
        fail("10–12 missing or stale evidence")
    if "10.2" in policy:
        a,b = evidence.get("translator"), evidence.get("reviewer")
        if not (_string(a) and _string(b) and a.strip().casefold()!=b.strip().casefold()):
            fail("10.2 independent review")
    ids = {"pages":[], "regions":[]}
    for i,(page, proof) in enumerate(zip(book["pages"],layout),1):
        pid = f"{i:04}"
        ids["pages"].append(pid)
        if not (isinstance(proof,dict) and proof.get("id")==pid and proof.get("outsideRegions")==0
                and isinstance(proof.get("report"),list) and len(proof["report"])==len(page["regions"])):
            fail("10.1 "+pid+" page integrity")
            continue
        if "12.2" in policy:
            outputs = evidence.get("outputs",{})
            out = outputs.get(pid) if isinstance(outputs,dict) else None
            ok = isinstance(out,dict) and out.get("format")=="png" and all(
                type(out.get(k)) is int and out[k]>0 for k in ("width","height","bytes"))
            if ok:
                edge = max(out["width"],out["height"])
                ok = (edge<=1920 and out["bytes"]<=4*1024**2) if policy["12.2"]=="screen" else edge>=2400
            if not ok:
                fail("12.2 "+pid+" output dimensions/compression")
        for j,(r,item) in enumerate(zip(page["regions"],proof["report"]),1):
            at = pid+"."+str(j)
            ids["regions"].append(at)
            if not isinstance(item,dict) or item.get("index")!=j or any(
                    bool(r.get(x))!=bool(item.get(x)) for x in ("keep","unchanged")):
                fail("10.1 "+at+" region integrity")
                continue
            if r.get("keep") or r.get("unchanged"):
                continue
            if "10.3" in policy:
                audit = item.get("audit") or {}
                clean = audit.get("clean") or {}
                if type(clean.get("japanese")) is not bool:
                    fail("10.3 "+at+" OCR absent")
                elif clean["japanese"] or audit.get("residual"):
                    if policy["10.3"]=="strict":
                        fail("10.3 "+at+" residue")
                    else:
                        report["review"].append("10.3 "+at+" inspect OCR")
            if r.get("effect"):
                continue
            metrics = (item.get("optimization") or {}).get("metrics") or {}
            if "density" in policy and not _number(metrics.get("density"),0,policy["density"]):
                fail("9.4 "+at+" ink density")
            limits = policy.get("limits")
            if limits and not (_number(item.get("size"),limits["size"],10**5) and
                               _number(metrics.get("lowContrast"),0,limits["lowContrast"])):
                fail("10.4 "+at+" size/contrast")
    if "10.1" in policy:
        mode = policy["10.1"]
        actual = evidence.get(mode)
        if not (isinstance(actual,list) and all(_string(x) for x in actual) and sorted(actual)==sorted(ids[mode])):
            fail("10.1 "+mode+" review coverage")
    if "12.4" in policy:
        expected = ids[policy["12.4"]]
        actual = evidence.get("comparisons")
        if not (isinstance(actual,dict) and set(actual)==set(expected) and all(_string(x) for x in actual.values())):
            fail("12.4 "+policy["12.4"]+" comparisons")
