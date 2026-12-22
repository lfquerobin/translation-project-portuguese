"""Bilingual manga interview and non-destructive sheet projection."""
from copy import deepcopy
from pathlib import Path
import runpy


def require(ok, hint):
    if not ok:
        raise ValueError(hint)


if __name__=="__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__).parse_args()
    raise SystemExit(0)

MODULES = [runpy.run_path(str(Path(__file__).with_name("manga_"+n+".py")))
           for n in ("text","art","quality")]
CATALOG = {k:v for m in MODULES for k,v in m["CATALOG"].items()}
PRESETS = ("preserve","balanced","professional","full","bilingual","custom")
LINKS = {"1.1":"style","1.2":"register","2.1":"honorifics","2.2":"names","2.3":"titles","2.4":"cultural",
         "2.5":"notes","4.1":"fonts","5.1":"sfx","5.4":"lettering","6.1":"scenario",
         "7.1":"restoration","9.1":"reading_order","12.2":"resolution","12.3":"layers"}
QUICK = {"1.1","2.1","5.1","6.1","7.1","12.1"}
GUIDED = QUICK | set("1.2 1.3 2.2 2.5 3.1 3.5 4.1 4.4 5.3 5.7 6.2 6.3 8.4 9.1 9.3 10.1 10.2 11.1 12.3 12.4".split())


def defaults(preset):
    require(preset in PRESETS, "manga_profile")
    letters = {k:r[2] for k,r in CATALOG.items()}
    for m in MODULES:
        letters.update(m["PROFILES"][preset])
    return letters


def options(k):
    return {chr(65+i):row for i,row in enumerate(CATALOG[k][3])}


def decode(letters):
    require(set(letters)==set(CATALOG), "manga IDs")
    for k,v in letters.items():
        require(isinstance(v,str) and v in options(k), k+" option")
    return {k:options(k)[v][0] for k,v in letters.items()}


def menu(lang, letters, mode="advanced", output="localized"):
    i = int(lang=="en")
    visible = QUICK if mode=="quick" else GUIDED if mode=="guided" else CATALOG
    for k,row in CATALOG.items():
        if k not in visible or (output in ("original","text") and int(k.split(".")[0])>2 and k!="12.1"):
            continue
        opts = options(k)
        yield dict(key="mg:"+k, prompt=row[i], options=list(opts), suggestion=letters[k],
                   labels={a:x[i+1] for a,x in opts.items()}, multiple=False, required=False)


def extract(obj):
    require(isinstance(obj,dict),"settings")
    return {k[3:]:obj.pop(k) for k in list(obj) if k.startswith("mg:")}


def resolve(base, request, project, lang):
    req, data = deepcopy(request), deepcopy(project)
    cfg = data.get("convencoes",{}).get("configuracao",{})
    old = cfg.get("settings",{})
    saved = extract(old)
    extract(cfg.get("origins",{}))
    answers = req.setdefault("answers",{})
    direct = extract(answers)
    if "format" in answers:
        require("formats" not in answers,"answers.formats")
        answers["formats"]=[answers.pop("format")]
    imported = {}
    if "import" in req:
        imp = req["import"]
        keys = imp["keys"]
        require(set(imp)=={"settings","keys"} and isinstance(imp["settings"],dict)
                and isinstance(keys,list) and keys and all(isinstance(k,str) and k in imp["settings"] for k in keys)
                and len(set(keys))==len(keys),"import.keys")
        imported = extract({k:imp["settings"][k] for k in keys})
        imp["keys"] = [k for k in keys if not k.startswith("mg:")]
        if not imp["keys"]:
            req.pop("import")
    preset = req.pop("manga_profile",direct.get("profile",saved.get("profile",imported.get("profile","balanced"))))
    letters = defaults(preset)
    details, origins = {}, {k:"default" for k in letters}
    explicit = req.pop("manga",{})
    require(isinstance(explicit,dict) and not set(explicit)&set(direct),"manga")
    for bucket, label in ((imported,"imported"),(saved,"saved"),(direct,"explicit"),(explicit,"explicit")):
        if bucket is saved and saved.get("profile") != preset:
            continue
        for k,v in sorted(bucket.items(),key=lambda item:item[0].startswith("detail:")):
            if k=="profile" and bucket is not explicit:
                continue
            if k.startswith("detail:") and bucket is not explicit:
                require(k[7:] in letters,k)
                details[k[7:]]=v
                continue
            require(k in letters,k)
            if letters[k]!=v:
                details.pop(k,None)
            letters[k],origins[k]=v,label
    extra=req.pop("manga_details",{})
    require(isinstance(extra,dict) and set(extra)<=set(letters),"manga_details")
    details.update(extra)
    values=decode(letters)
    for k in list(details):
        if k.startswith("11.") or values[k] in ("custom","licensed","supplied","ocr","strict"):
            continue
        require(k not in extra,k+" inactive detail")
        details.pop(k)
    conflicts=[]
    def conflict(keys,pt,en):
        conflicts.append(dict(keys=keys,message=en if lang=="en" else pt))
    def sync(name,value,k):
        if name in answers and answers[name]!=value:
            conflict([name,"mg:"+k],"Respostas incompatíveis.","Incompatible answers.")
        else:
            answers[name]=value
    fmt=values["12.1"]
    if fmt!="source":
        sync("delivery",{"html":"original","both":"both"}.get(fmt,"localized"),"12.1")
        sync("formats",["html","cbz"] if fmt=="both" else [fmt],"12.1")
    output=answers.get("delivery",old.get("delivery",req.get("facts",{}).get("delivery")))
    for k,name in LINKS.items():
        if saved and k in ("9.1","12.3") and values[k]=="source" and name not in answers:
            # Sheet authority replaces any previous explicit projection.
            old.pop(name,None)
            cfg.get("origins",{}).pop(name,None)
        if output not in ("localized","both") and int(k.split(".")[0])>2:
            continue
        choices={v[0]:a for a,v in options(k).items()}
        if k=="5.1":
            choices["replace"]="C"
        legacy=answers.get(name, old.get(name) if not saved else None)
        if legacy in choices and origins[k]!="explicit":
            letters[k]=choices[legacy]
            origins[k]="legacy"
        elif values[k]!="source" or k not in ("12.3","9.1"):
            v=values[k]
            if k=="5.1":
                v={"safe":"replace","custom":"selective"}.get(v,v)
            sync(name,v,k)
    values=decode(letters)
    if values["4.1"]!="system" and output in ("localized","both"):
        family=details.get("4.1",answers.get("font_family",old.get("font_family")))
        if family:
            details["4.1"]=family
            sync("font_family",family.get("family") if isinstance(family,dict) else family,"4.1")
    if not old and "kind" not in req and "kind" not in answers and not req.get("facts",{}).get("kind"):
        req.setdefault("profile","manga")
    if old.get("kind") and not any(k in req for k in ("kind","profile")):
        req["profile"]=cfg.get("profile",old["kind"])
    result=base(req,data,lang)
    require(result["kind"] in ("manga","comic","webtoon","image","illustrated"),"visual project required")
    active=result["settings"].get("delivery")
    if active in ("localized","both"):
        for k,v in values.items():
            if (v=="custom" or v in ("licensed","supplied")) and not details.get(k):
                result["pending"].append("mg:detail:"+k)
                result["questions"].append(dict(key="mg:detail:"+k,required=True,options=[],prompt=CATALOG[k][lang=="en"]))
        if not any(k.startswith("mg:detail:4.") for k in result["pending"]):
            MODULES[0]["_details"](values,details)
        if values["10.3"]!="standard" and "10.3" not in details:
            result["warnings"].append("10.3 · OCR local na ficha" if lang=="pt" else "10.3 · local OCR required on sheet")
        pairs=[("5.1","D","5.2","B"),("5.1","D","5.3","B"),("5.1","D","7.1","A"),
               ("5.2","C","5.1","AB"),("5.2","C","7.1","A")]
        pairs += [(k,"B","7.1","A") for k in ("6.1","6.2","6.3")]
        for k,a,j,b in pairs:
            if letters[k]==a and letters[j] in b:
                conflict(["mg:"+k,"mg:"+j],"Revise a política de arte.","Review artwork policy.")
    result["conflicts"].extend(conflicts)
    result.update(manga=letters,manga_profile=preset,manga_details=details)
    items=dict(letters,profile=preset)
    items.update({"detail:"+k:v for k,v in details.items()})
    for k,v in items.items():
        name="mg:"+k
        result["settings"][name]=v
        provenance=origins.get(k,"explicit")
        result["provenance"][name]=provenance
        result["origins"][name]="confirmed" if req.get("confirm") is True or provenance in ("explicit","saved") else (
            "default" if provenance=="default" else "inferred")
    questions=[q for q in result["questions"] if q["required"] or q["key"] not in LINKS.values()]
    questions.extend(q for q in menu(lang,letters,result["mode"],active)
                     if origins[q["key"][3:]] not in ("saved","explicit") or
                     any(q["key"] in c["keys"] for c in conflicts))
    result["questions"]=questions
    visible=menu(lang,letters,"advanced",active)
    rows=[q["key"][3:]+q["suggestion"]+" · "+q["prompt"]+" — "+q["labels"][q["suggestion"]]
          for q in visible]
    result["summary"]+="\nManga · "+preset+"\n"+"\n".join(rows+[c["message"] for c in conflicts])
    return result


def compose(source, settings):
    book=deepcopy(source)
    raw=extract(dict(settings))
    raw.pop("profile",None)
    details={k[7:]:raw.pop(k) for k in list(raw) if k.startswith("detail:")}
    values=decode(raw)
    report={k:[] for k in ("blockers","tasks","review","warnings","changes")}
    if book.get("delivery",{}).get("mode")=="original":
        standard=decode(defaults("balanced"))
        values={k:(v if k.startswith(("1.","2.")) else standard[k]) for k,v in values.items()}
    MODULES[2]["prefill"](book,values,details,report)
    for module in MODULES:
        module["apply"](book,values,details,report)
        if book.get("delivery",{}).get("mode")=="original":
            break
    for i,(before,after) in enumerate(zip(source["pages"],book["pages"]),1):
        # Restoring a protected region requires a separate new editorial decision.
        current=list(after["regions"])
        retained=set()
        for item in after.get("retainedArt",[])[len(before.get("retainedArt",[])):]:
            retained.add(item["index"])
            current.insert(item["index"]-1,item["region"])
        for j,(a,b) in enumerate(zip(before["regions"],current),1):
            if (a.get("locked") or a.get("approved")) and (j in retained or a!=b):
                report["blockers"].append(f"{i}.{j} protected region")
    return book,report
