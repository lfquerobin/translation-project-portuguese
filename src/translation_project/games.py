"""Traduza uma cópia sem executar o roteiro do jogo."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

FORMATS = {"json", "rpy", "ink", "yarn", "twee", "tw"}
PROTECTED = re.compile(
    r"\\(?:[a-zA-Z]+(?:\[[^\]\r\n]*\])?|.)|\{[^{}\r\n]*\}|\[[^\[\]\r\n]*\]|"
    r"\$[\w.]+|%([0-9]+\$)?[-+0 #]*\d*(?:\.\d+)?[sdif]|%\d+|%%|"
    r"</?[\w:.-]+(?:\s[^<>]*)?/?>|<<|>>|->|<-|//|/\*|\*/|<>|[\[\]{}\\$]|\r|\n|\t")


def tool(name):
    return runpy.run_path(str(Path(__file__).with_name(name+".py")))


def need(ok, field):
    if not ok:
        raise ValueError(field)


def load(path):
    with path.open("rb") as f:
        data = f.read(16777217)
    need(len(data) <= 16777216, "16 MiB")
    return data


def tokens(value, fmt):
    result = [m[0] for m in PROTECTED.finditer(value)]
    if fmt in ("ink", "yarn"):
        result += re.findall(r"#|[|~]", value)
    if fmt in ("twee", "tw"):
        result += re.findall(r"\b_\w+|\|", value)
    return result


def rpg_need(test, where):
    if not test:
        raise ValueError("RPG Maker: " + str(where))


def unique(items):
    result = dict(items)
    rpg_need(len(result) == len(items), "duplicate key")
    return result


def events(items, path, fields):
    choices, branches = {}, {}
    speaker = ""
    for index, cmd in enumerate(items):
        code = cmd["code"]
        level = cmd.get("indent", 0)
        values = cmd["parameters"]
        rpg_need(type(level) == int and level >= 0 and isinstance(values, list), path)
        for depth in list(branches):
            if depth >= level:
                del branches[depth]
        route = [branches[k] for k in sorted(branches)]
        start = f"{path}/{index}/parameters"

        def mark(key, role, **extra):
            fields[key] = dict(scene=path, role=role, speaker=speaker if code == 401 else "",
                               route=route, **extra)

        if code == 101:
            speaker = values[4] if len(values) > 4 else ""
            if speaker:
                mark(start+"/4", "speaker")
        elif code in (401, 405):
            rpg_need(values and isinstance(values[0], str), start)
            mark(start+"/0", "line")
        elif code == 102:
            rpg_need(values and isinstance(values[0], list) and values[0], start)
            choices[level] = (start, values[0])
            for k, label in enumerate(values[0]):
                rpg_need(isinstance(label, str) and label.strip(), start)
                mark(f"{start}/0/{k}", "choice")
        elif code in (402, 403):
            rpg_need(level in choices, start)
            owner, labels = choices[level]
            if code == 402:
                k = values[0]
                rpg_need(type(k) == int and 0 <= k < len(labels) and values[1] == labels[k], start)
                origin = f"{owner}/0/{k}"
                mark(start+"/1", "mirror", linked=origin)
                branches[level] = origin
            else:
                branches[level] = owner+"/cancel"
        elif code == 404:
            choices.pop(level, None)
        elif code == 320:
            mark(start+"/1", "name")
        elif code in (324, 325):
            mark(start+"/1", "description")


def scan_rpg(text, add):
    def invalid(value):
        raise ValueError(value)
    tree = json.loads(text.removeprefix("\ufeff"), object_pairs_hook=unique, parse_constant=invalid)
    rpg_need(isinstance(tree, (dict, list)), "JSON")
    tokens = iter(re.finditer(r'"(?:[^"\\]|\\.)*"', text))
    fields = {}
    names = {"name", "nickname", "description", "profile", "message1", "message2", "message3", "message4"}

    def walk(value, path):
        if isinstance(value, dict):
            if "displayName" in value and "events" in value:
                fields[path+"/displayName"] = dict(scene=path, role="map")
            if re.fullmatch(r"/\d+", path) and "id" in value and any(
                    k in value for k in ("iconIndex", "classId", "battlerName", "learnings", "description")):
                for key in names.intersection(value):
                    fields[path+"/"+key] = dict(scene=path, role=key)
            for key, item in value.items():
                next(tokens)
                walk(item, path+"/"+key.replace("~", "~0").replace("/", "~1"))
        elif isinstance(value, list):
            if path.endswith("/list") and value and all(isinstance(c, dict) and "code" in c
                    and "parameters" in c for c in value):
                events(value, path, fields)
            for i, item in enumerate(value):
                walk(item, f"{path}/{i}")
        elif isinstance(value, str):
            token = next(tokens)
            if path in fields:
                meta = fields.pop(path)
                if value.strip():
                    add(token.start(), token.end(), value, path, **meta)

    walk(tree, "")
    rpg_need(not fields, "missing or non-text field")


def script_need(test, where):
    if not test:
        raise ValueError("Sintaxe sem suporte / " + str(where))


def scripts(text, fmt, add):
    offset = int(text.startswith("\ufeff"))
    scene, in_body = "", False
    route, skip = [], None
    for line, raw in enumerate(text[offset:].splitlines(keepends=True), 1):
        base = offset
        offset += len(raw)
        raw = raw.rstrip("\r\n")
        s = raw.strip()
        if not s:
            continue
        indent = len(raw) - len(raw.lstrip())
        if skip is not None:
            if indent > skip:
                continue
            skip = None
        while route and indent <= route[-1][0]:
            route.pop()

        def emit(match, role="line", speaker="", group="body", **extra):
            start, end = match.span(group)
            value = s[start:end]
            if value.strip():
                add(base + indent + start, base + indent + end, value, str(line) + ":" + str(start),
                    scene, role, speaker, [pos for _, pos in route], **extra)

        if fmt == "rpy":
            if s.startswith(("#", "$")):
                continue
            if re.match(r"(?:(?:init|early|[+-]?\d+)\s+)*(?:python|screen|transform|style|init)\b", s):
                skip = indent
                continue
            label = re.match(r"(?:label|translate)\s+([^\s:(]+(?:\s+\w+)?).*:", s)
            if label:
                if re.match(r"translate\s+\S+\s+(?:python|style)\s*:", s):
                    skip = indent
                    continue
                scene = label[1]
                route.clear()
                continue
            if re.match(r"(?:if|elif|else|menu|while)\b.*:", s):
                route.append((indent, line))
                continue
            if re.match(r"(?:old|define|default|image|play|queue|voice|show|hide|scene|jump|call|return|pause|with|stop|sound|extend\s*=)\b", s):
                continue
            match = re.fullmatch(r'(?:(?P<actor>[\w.]+(?:\s+[\w@.]+)*|"[^"]*")\s+)?'
                                 r'"(?P<body>(?:[^"\\]|\\.)*)"(?P<choice>(?:\s+if\s+.+)?\s*:)?'
                                 r'(?:\s+with\s+[\w.]+)?\s*(?:#.*)?', s)
            if not match:
                script_need('"' not in s and not re.match(r"(?:\w+\s+)?'", s), line)
                continue
            choice = bool(match["choice"])
            actor = match["actor"] or ""
            script_need(actor not in ("text", "add", "button", "use", "textbutton", "key"), line)
            emit(match, "choice" if choice else "line", actor)
            if choice:
                route.append((indent, line))
        elif fmt == "yarn":
            if not in_body:
                if s.startswith("title:"):
                    scene = s[6:].strip()
                if s == "---":
                    script_need(scene, line)
                    in_body = True
                continue
            if s == "===":
                scene, in_body = "", False
                route.clear()
                continue
            if s.startswith("//"):
                continue
            if s.startswith("<<"):
                script_need(s.endswith(">>") or ">> //" in s, line)
                continue
            match = re.fullmatch(r'(?P<choice>->\s+)?(?P<actor>[^:#<>]+:\s+)?'
                                 r'(?P<body>.+?)(?:\s+(?:#|<<|//).*)?', s)
            script_need(match and "<<" not in match["body"] and "[[" not in s, line)
            emit(match, "choice" if match["choice"] else "line", (match["actor"] or "").strip())
            if match["choice"]:
                route.append((indent, line))
        elif fmt == "ink":
            if s.startswith("="):
                script_need(not s.startswith("=== function"), line)
                scene = s.strip("= ")
                route.clear()
                continue
            if re.match(r"^(?:VAR|CONST|LIST|EXTERNAL|INCLUDE)\b", s) or s.startswith(("//", "~", "->", "#", "<-", "TODO:")):
                continue
            script_need("/*" not in s and "*/" not in s and not s.startswith(("{", "}", "- ")), line)
            match = re.fullmatch(r"(?P<choice>[*+]+[ \t]*)?(?:\([\w.]+\)\s*)?"
                                 r"(?:\{[^{}]+\}\s*)?(?P<body>.*?)(?:\s*(?:->|#|//).*)?", s)
            script_need(match, line)
            value = match["body"]
            if not value:
                continue
            destination = re.search(r"->\s*([\w.]+)", s[match.end("body"):])
            meta = {"destination": destination[1]} if destination else {}
            script_need(not re.search(r"\{[^}]*[:|]", value), line)
            if "[" in value or "]" in value:
                script_need(match["choice"] and re.fullmatch(r"\[[^\[\]]+\]", value), line)
                sub = re.search(r"\[(?P<body>[^\[\]]+)\]", s)
                emit(sub, "choice", **meta)
            else:
                emit(match, "choice" if match["choice"] else "line", **meta)
            if match["choice"]:
                route.append((indent, line))
        else:
            if s.startswith("::"):
                scene = re.split(r"\s*[\[{]", s[2:].strip())[0]
                in_body = scene not in ("StoryTitle", "StoryData", "StoryInit", "StoryStylesheet",
                                        "StoryScript") and not re.search(r"\b(script|stylesheet)\b", s)
                route.clear()
                continue
            if not in_body:
                continue
            script_need(not re.search(r"<<|>>|<[/!]?\w|/\*|\([^)]*:", s), line)
            cursor = 0
            for link in re.finditer(r"\[\[([^\[\]]+)\]\]", s):
                plain = s[cursor:link.start()]
                script_need("[" not in plain and "]" not in plain, line)
                if plain.strip():
                    add(base+indent+cursor, base+indent+link.start(), plain, f"{line}:{cursor}", scene)
                parts = re.split(r"(->|<-|\|)", link[1])
                script_need(len(parts) in (1, 3), line)
                if len(parts) == 3:
                    left, sep, right = parts
                    value = right if sep == "<-" else left
                    start = link.start(1) + (len(left)+2 if sep == "<-" else 0)
                    script_need(left.strip() and right.strip(), line)
                    add(base+indent+start, base+indent+start+len(value), value, f"{line}:{start}",
                        scene, "choice", destination=left if sep == "<-" else right)
                cursor = link.end()
            tail = s[cursor:]
            script_need("[" not in tail and "]" not in tail, line)
            if tail.strip():
                add(base+indent+cursor, base+indent+len(s), tail, f"{line}:{cursor}", scene)
    script_need(fmt != "yarn" or not in_body, "===")


def scan(raw, fmt, settings, unit, volume):
    need(settings["kind"] in ("game", "visual_novel") and settings["delivery"] == "document",
         "game / visual_novel + document")
    need(fmt in FORMATS and fmt in settings["formats"], "formats")
    text = raw.decode("utf8")
    need("\0" not in text, "NUL")
    spans, rows, positions = [], [], {}

    def add(a, b, value, location, scene, role="line", speaker="", route=None, **extra):
        need(len(rows) < 100000 and location not in positions and (not spans or a >= spans[-1][1]), location)
        if role == "mirror":
            index = positions[extra["linked"]]
        else:
            index = positions[location] = len(rows)
            rows.append(dict(id=location, scene=scene, role=role, speaker=speaker, route=route or [],
                             source=value, target=None, protected=tokens(value, fmt), **extra))
        spans.append((a, b, index))

    if fmt == "json":
        scan_rpg(text, add)
    else:
        scripts(text, fmt, add)
    need(rows, "Nenhum diálogo compatível")
    limit = int(settings.get("game_limit", "0"))
    need(0 <= limit <= 9999, "game_limit")
    plan = dict(format=fmt, sha256=sha256(raw).hexdigest(), unit=unit, volume=volume,
                source_language=settings["source_language"], target_language=settings["target_language"],
                kind=settings["kind"], game_limit=limit, segments=rows)
    return plan, text, spans


def render(bundle, plan):
    expected, text, spans = bundle
    fmt = expected["format"]
    limit = expected["game_limit"]
    rows = plan.get("segments") if isinstance(plan, dict) else None
    need(isinstance(rows, list) and all(isinstance(r, dict) for r in rows)
         and dict(plan, segments=[dict(r, target=None) for r in rows]) == expected,
         "source / settings / structure")
    for row in rows:
        value, key = row.get("target"), row["id"]
        need(isinstance(value, str) and value.strip() and "\0" not in value, "target " + key)
        need(tokens(value, fmt) == row["protected"], "protected " + key)
        if fmt != "json":
            need(value.splitlines() == [value], "line " + key)
            original = row["source"]
            need(re.findall(r"^\s+|\s+$", original) == re.findall(r"^\s+|\s+$", value),
                 "spacing " + key)
        if fmt == "rpy":
            need(re.fullmatch(r'(?:[^"\\]|\\.)*', value), "quotes " + key)
        if fmt == "ink":
            need(not re.match(r"\s*(?:[=~*+#{}]|-\s|VAR\b|CONST\b|EXTERNAL\b|INCLUDE\b|LIST\b)", value),
                 "Ink syntax " + key)
        if fmt in ("tw", "twee"):
            need(not re.search(r"\([^)]*:", value), "Twee macro " + key)
        if limit:
            need(all(len(s) <= limit for s in value.splitlines()), "game_limit " + key)
    issues = tool("integrity")["inspect_pairs"]([r["source"] for r in rows], [r["target"] for r in rows], "."+fmt)
    need(not any(i["error"] for i in issues), "integrity " + str(issues[:3]))
    parts = []
    last = 0
    for a, b, index in spans:
        row = rows[index]
        value = row["target"]
        parts.append(text[last:a])
        parts.append(text[a:b] if value == row["source"] else
                     json.dumps(value, ensure_ascii=False) if fmt == "json" else value)
        last = b
    parts.append(text[last:])
    result = "".join(parts).encode()
    need(len(result) <= 16777216, "16 MiB")
    return result


def check(bundle, data, settings, targets=None):
    expected = bundle[0]
    other = scan(data, expected["format"], settings, expected["unit"], expected["volume"])[0]
    rows = []
    for a, b in zip(expected["segments"], other["segments"], strict=True):
        need(all(a.get(k) == b.get(k) for k in ("scene", "route", "role", "protected", "destination")),
             "branch")
        rows.append(dict(a, target=b["source"]))
    if targets is not None:
        need(rows == targets, "reopened text")
    need(render(bundle, dict(expected, segments=rows)) == data, "commands / links / layout")


def delivery(args, settings):
    need(args.source.suffix.lower() == args.final.suffix.lower(), "format")
    bundle = scan(load(args.source), args.source.suffix[1:].lower(), settings, args.unit, args.volume)
    check(bundle, load(args.final), settings)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--project", type=Path, required=True)
    cli.add_argument("--unit", required=True)
    cli.add_argument("--volume")
    modes = cli.add_mutually_exclusive_group()
    modes.add_argument("--apply", type=Path)
    modes.add_argument("--compare", action="store_true")
    args = cli.parse_args(argv)
    try:
        parse = tool("configure")["parse"]
        config = parse(load(args.project/"projeto.json"))["convencoes"]["configuracao"]
        need(args.volume or not any(k.startswith("volume/") for k in config["overrides"]), "--volume")
        settings = tool("hybrid")["effective"](config, args.unit, args.volume)
        fmt = args.source.suffix[1:].lower()
        bundle = scan(load(args.source), fmt, settings, args.unit, args.volume)
        if args.apply or args.compare:
            need(args.output.suffix.lower() == "."+fmt, "extension")
            if args.compare:
                check(bundle, load(args.output), settings)
                print(json.dumps(dict(ok=True, segments=len(bundle[0]["segments"]))))
                return 0
            plan = parse(load(args.apply))
            result = render(bundle, plan)
            check(bundle, result, settings, plan["segments"])
        else:
            need(args.output.suffix.lower() == ".json", "plan.json")
            result = json.dumps(bundle[0], ensure_ascii=False, indent=2).encode()
        need(len(result) <= 16777216, "16 MiB")
        with args.output.open("xb") as f:
            f.write(result)
        print(json.dumps(dict(output=str(args.output), sha256=sha256(result).hexdigest(),
                              segments=len(bundle[0]["segments"]))))
        return 0
    except (ValueError, KeyError, IndexError, OSError, AttributeError, TypeError, RuntimeError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
