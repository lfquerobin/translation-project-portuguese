"""Traduza uma cópia da legenda ou do roteiro."""
import html
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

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



TIMED = {"ssa", "ttml", "dfxp", "imsc"}
XML = {"ttml", "dfxp", "imsc", "fdx"}


def lines(raw):
    offset = 3 if raw.startswith(b"\xef\xbb\xbf") else 0
    for part in raw[offset:].splitlines(True):
        yield offset, part.rstrip(b"\r\n").decode()
        offset += len(part)


def ssa(raw, add, av):
    normalized, events = [], []
    fields = []
    section = ""
    positions = dict(zip("1 2 3 5 6 7 9 10 11".split(), "123789456"))
    for offset, line in lines(raw):
        if line.startswith("["):
            section = line.strip().lower()
            fields = []
            if section == "[v4 styles]":
                line = "[V4+ Styles]"
        key, _, body = line.partition(":")
        if key == "Format":
            fields = [f.strip().lower() for f in body.split(",")]
        if section == "[v4 styles]" and key == "Style":
            parts = body.split(",")
            i = fields.index("alignment")
            parts[i] = positions[parts[i].strip()]
            line = "Style:" + ",".join(parts)
        if section == "[events]" and key == "Dialogue":
            need(fields[-1:] == ["text"] and len(set(fields)) == len(fields), "SSA Format")
            parts = body.lstrip().split(",", len(fields)-1)
            need(len(parts) == len(fields), "SSA fields")
            end = offset + len(line.encode())
            events.append((end, parts[-1], dict(zip(fields, parts)).get("name", "")))
            line = re.sub(r"\\a(\d+)", lambda m: "\\an"+positions[m[1]], line)
        normalized.append(line)
    cues = list(av["ass_events"]("\n".join(normalized)))
    need(cues, "SSA events")
    for i, (cue, (end, value, actor)) in enumerate(zip(cues, events, strict=True), 1):
        add(end-len(value.encode()), end, value, "subtitle", str(i), actor, [cue.start, cue.end])
    return cues


def fountain(raw, add):
    rows = list(lines(raw))
    title = bool(rows and re.match(r"(?i)(title|credit|author[s]?|source|draft date|contact):", rows[0][1]))
    speaker = comment = ""
    fresh = True
    for i, (offset, line) in enumerate(rows):
        value = line.strip()
        if title:
            title = bool(value)
            continue
        if comment or value.startswith(("/*", "[[")):
            comment = comment or ("*/" if value.startswith("/*") else "]]")
            if comment in value:
                need(value.endswith(comment), "inline note")
                comment = ""
            continue
        if not value or value.startswith(("#", "=")):
            speaker, fresh = "", True
            continue
        prefix = re.match(r"(?i)^(?:(?:INT\.?/EXT|INT|EXT|EST|I/E)\.?\s+|\.(?!\.))", value)
        role = "Action"
        if fresh and prefix:
            role = "Scene Heading"
            value = re.sub(r"\s*#[^#]+#$", "", value[prefix.end():]).strip()
        elif value.startswith(">"):
            role = "Centered" if value.endswith("<") else "Transition"
            value = value[1:-1 if role == "Centered" else None].strip()
        elif value.startswith(("!", "~")):
            role = "Lyrics" if value[0] == "~" else "Action"
            value = value[1:].strip()
        elif speaker:
            role = "Dialogue"
            if value.startswith("(") and value.endswith(")"):
                role, value = "Parenthetical", value[1:-1].strip()
        elif fresh and value.isupper() and value.endswith("TO:"):
            continue
        elif fresh and (value.startswith("@") or (value.split("(")[0].isupper()
                        and i+1 < len(rows) and rows[i+1][1].strip())):
            speaker, fresh = value, False
            continue
        need(value, "Fountain text")
        start = offset + len(line[:line.index(value, len(line)-len(line.lstrip())+
                       (prefix.end() if role == "Scene Heading" else 0))].encode())
        add(start, start+len(value.encode()), value, role, str(i+1), speaker, None)
        fresh = False
    need(not comment, "unfinished note")


def read(raw, fmt, add, lang=None):
    need(len(raw) <= 16777216 and b"\0" not in raw, "UTF-8 / size")
    if fmt == "fountain":
        fountain(raw, add)
        return [], None
    av = tool("audiovisual")
    if fmt == "ssa":
        try:
            return ssa(raw, add, av), None
        except (KeyError, IndexError) as error:
            raise ValueError("SSA style or event") from error
    need(fmt in XML, "format")
    rows, edit = tool("screen_xml")["extract"](raw, fmt, add, lang)
    return [av["Cue"](*row) for row in rows], edit


def cues_for(path):
    return read(load(path), path.suffix[1:].lower(), lambda *args: None)[0]


def tokens(value, fmt):
    pattern = r"\{[^{}]*\}|\\[Nnh]|[{}\\]" if fmt == "ssa" else (
        r"\[\[.*?\]\]|/\*.*?\*/|\[\[|\]\]|/\*|\*/|\\.|\*+|_+|<|>" if fmt == "fountain" else r"\t")
    return re.findall(pattern+r"|\r|\n", value)


def scan(raw, fmt, settings, unit, volume):
    need(fmt in settings["formats"] and settings["delivery"] == "document", "formats / delivery")
    if fmt in TIMED:
        need(settings["kind"] == "subtitles" and settings["timing"] == "preserve", "timing")
    else:
        need(settings["kind"] in ("screenplay", "play", "document"), "screenplay")
    plan = dict(format=fmt, sha256=sha256(raw).hexdigest(), unit=unit, volume=volume,
                segments=[], **{k: settings[k] for k in ("kind", "source_language", "target_language")})
    spans = []

    def add(a, b, value, role, uid, speaker, times):
        need(value.strip(), "empty text")
        need(len(spans) < 100000 and (not spans or spans[-1][1] <= a), "segments")
        spans.append((a, b))
        plan["segments"].append(dict(id=str(len(spans)), role=role, paragraph=uid, speaker=speaker,
                                     times_ms=times, source=value, target=None, protected=tokens(value, fmt)))

    cues, edit = read(raw, fmt, add, settings["target_language"])
    need(spans, "no text")
    return plan, raw, spans, cues, edit


def render(bundle, plan):
    expected, raw, spans, _, edit = bundle
    fmt = expected["format"]
    rows = plan.get("segments") if isinstance(plan, dict) else None
    need(isinstance(rows, list) and all(isinstance(r, dict) for r in rows)
         and dict(plan, segments=[dict(r, target=None) for r in rows]) == expected,
         "source / settings / structure")
    parts, last = [], 0
    if edit:
        a, last, replacement = edit
        parts.extend([raw[:a], replacement])
    for (a, b), row in zip(spans, rows, strict=True):
        value, key = row.get("target"), row["id"]
        need(isinstance(value, str) and value.strip() and "\0" not in value, "target " + key)
        need(tokens(value, fmt) == row["protected"], "protected " + key)
        need(re.findall(r"^\s+|\s+$", row["source"]) == re.findall(r"^\s+|\s+$", value), "spacing "+key)
        if row["role"] == "Parenthetical":
            need(re.findall(r"[()]", value) == re.findall(r"[()]", row["source"]), "parenthetical")
        text = html.escape(value, quote=False).replace("\r", "&#13;") if fmt in XML else value
        parts.extend([raw[last:a], raw[a:b] if value == row["source"] else text.encode()])
        last = b
    issues = tool("integrity")["inspect_pairs"]([r["source"] for r in rows], [r["target"] for r in rows], "."+fmt)
    need(not any(i["error"] for i in issues), "integrity " + str(issues[:3]))
    return b"".join(parts+[raw[last:]])


def check(bundle, data, settings, profile, targets=None):
    plan = bundle[0]
    other, _, _, cues, _ = scan(data, plan["format"], settings, plan["unit"], plan["volume"])
    rows = []
    for a, b in zip(plan["segments"], other["segments"], strict=True):
        need(all(a[k] == b[k] for k in ("paragraph", "role", "speaker", "times_ms")), "structure")
        rows.append(dict(a, target=b["source"]))
    if targets is not None:
        need(rows == targets, "reopened text")
    need(render(bundle, dict(plan, segments=rows)) == data, "metadata / layout")
    if cues:
        av = tool("audiovisual")
        need(profile in av["PROFILES"], "--profile")
        report = av["audit"](cues, profile, source=bundle[3])
        need(not report["errors"] and not any(report["counts"].get(k)
             for k in ("width", "lines", "cps", "combined_cps")), str(report["counts"]))
        return report["counts"]
    return {}


def profile_for(project, profile):
    if not (project/"projeto.json").is_file():
        return profile
    kind = tool("configure")["parse"](load(project/"projeto.json")).get("tipo_obra")
    if kind in ("anime", "series", "film", "serie", "filme"):
        if "filme" in tool("audiovisual")["PROFILES"]:
            kind = {"series": "serie", "film": "filme"}.get(kind, kind)
        need(not profile or profile == kind, "--profile")
        return kind
    return profile


def delivery(args, settings):
    need(args.source.suffix.lower() == args.final.suffix.lower(), "format")
    bundle = scan(load(args.source), args.source.suffix[1:].lower(), settings, args.unit, args.volume)
    check(bundle, load(args.final), settings, profile_for(args.project, args.profile))



def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--project", type=Path, required=True)
    cli.add_argument("--unit", required=True)
    cli.add_argument("--volume")
    cli.add_argument("--profile")
    modes = cli.add_mutually_exclusive_group()
    modes.add_argument("--apply", type=Path)
    modes.add_argument("--compare", action="store_true")
    args = cli.parse_args(argv)
    try:
        parse = tool("configure")["parse"]
        config = parse(load(args.project/"projeto.json"))["convencoes"]["configuracao"]
        need(args.volume or not any(k.startswith("volume/") for k in config["overrides"]), "--volume")
        settings = tool("hybrid")["effective"](config, args.unit, args.volume)
        profile = profile_for(args.project, args.profile)
        warnings = {}
        fmt = args.source.suffix[1:].lower()
        bundle = scan(load(args.source), fmt, settings, args.unit, args.volume)
        if args.apply or args.compare:
            need(args.output.suffix.lower() == "."+fmt, "extension")
            if args.compare:
                warnings = check(bundle, load(args.output), settings, profile)
                print(json.dumps(dict(ok=True, warnings=warnings, segments=len(bundle[0]["segments"]))))
                return 0
            plan = parse(load(args.apply))
            result = render(bundle, plan)
            warnings = check(bundle, result, settings, profile, plan["segments"])
        else:
            need(args.output.suffix.lower() == ".json", "plan.json")
            result = json.dumps(bundle[0], ensure_ascii=False, indent=2).encode()
        need(len(result) <= 16777216, "16 MiB")
        with args.output.open("xb") as f:
            f.write(result)
        print(json.dumps(dict(warnings=warnings, output=str(args.output), sha256=sha256(result).hexdigest(),
                              segments=len(bundle[0]["segments"]))))
        return 0
    except (ValueError, KeyError, IndexError, OSError, AttributeError, TypeError, RuntimeError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
