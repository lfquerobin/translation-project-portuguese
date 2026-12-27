def slug(value):
    import unicodedata as ud
    if not isinstance(value, str):
        raise ValueError("work / work_type")
    result = []
    for char in ud.normalize("NFC", value).casefold():
        if "LATIN" in ud.name(char, ""):
            char = ud.normalize("NFKD", char)[0]
        if char.isalnum() or (ud.category(char).startswith("M") and result and result[-1] != "-"):
            result.append(char)
        elif result and result[-1] != "-":
            result.append("-")
    text = "".join(result).strip("-")
    if not text:
        raise ValueError("work / work_type")
    return text


def project_name(work, kind):
    suffix = slug(kind)
    name = slug(work) + "-" + suffix
    if len(name.encode()) > 240:
        raise ValueError("project name > 240 bytes")
    return name, suffix


def request_kind(req):
    return (req.get("work_type") or req.get("kind") or req.get("answers", {}).get("kind")
            or req.get("profile"))


def normalize_profile(req):
    aliases = {"anime": "subtitles", "series": "subtitles", "film": "subtitles",
               "visual-novel": "visual_novel", "light-novel": "light_novel", "web-novel": "web_novel"}
    profile = req.get("profile")
    if profile in aliases:
        req.setdefault("work_type", profile)
        req["profile"] = aliases[profile]


def prepare_path(args, parse):
    if not getattr(args, "parent", None):
        return
    if not args.request or args.resume or args.rollback or args.parent.is_symlink():
        raise ValueError("--parent / --request")
    req = parse(args.request.read_bytes())
    name, _ = project_name(req.get("work"), request_kind(req))
    args.project = args.parent / name
    if args.project.exists() or args.project.is_symlink():
        raise ValueError("existing project: " + name)


def identify(data, req, result, settings, args):
    work = result.get("work")
    kind = req.get("work_type") or data.get("tipo_obra") or settings.get("kind")
    if not work or not kind:
        return
    name, suffix = project_name(work, kind)
    if data.get("tipo_obra", suffix) != suffix:
        raise ValueError("work_type")
    if getattr(args, "parent", None) and args.project.name != name:
        raise ValueError("work_type")
    result.update(project_name=name, work_type=suffix, directory=str(args.project.resolve()))
    data.update(nome_projeto=name, tipo_obra=suffix)
