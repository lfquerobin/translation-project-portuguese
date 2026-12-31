"""Confere legendas sem alterar o arquivo. Tempos em milissegundos."""

import argparse
from collections import Counter
from dataclasses import dataclass
import html
import json
from pathlib import Path
import re
import unicodedata

PROFILES = {
    "filme": (42, 17, 1000, 7000),
    "serie": (42, 18, 900, 7000),
    "anime": (40, 17, 800, 6500),
}
OVERRIDE = re.compile(r"\{[^{}]*\}")
MARKUP = re.compile(r"</?(?:[bius]|font|ruby|rt|v|c|lang)(?=[. >])[^>]*>|<[\d:.]+>", re.I)


@dataclass
class Cue:
    start: int
    end: int
    text: str
    controls: tuple
    position: str
    style: dict | None = None
    canvas: tuple = (384, 288)
    placed: bool = False
    art: tuple = ()
    replica: int = 0
    invalid: bool = False


def millis(value, kind):
    pattern = {
        ".srt": r"(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})",
        ".vtt": r"(?:(\d{2,}):)?([0-5]\d):([0-5]\d)\.(\d{3})",
        ".ass": r"(\d+):([0-5]\d):([0-5]\d)\.(\d{2})",
    }[kind]
    match = re.fullmatch(pattern, value.strip())
    if not match:
        raise ValueError(f"Tempo inválido: {value}")
    h, m, s, f = match.groups("0")
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(f.ljust(3, "0"))


def ass_events(data, errors=None, *, drawings=False):
    section = ""
    fields = []
    styles = {}
    canvas = tuple(int(m[1]) if (m := re.search(r"(?mi)^PlayRes"+axis+r":\s*(\d+)",data)) else default
                   for axis,default in (("X",384),("Y",288)))
    for n, line in enumerate(data.splitlines(), 1):
        if line.startswith("["):
            section = line.strip().lower()
            fields = []
            continue
        key, _, body = line.partition(":")
        if section not in ("[v4+ styles]", "[events]"):
            continue
        if key == "Format":
            fields = [f.strip().lower() for f in body.split(",")]
        elif key == "Style" and section == "[v4+ styles]":
            style = dict(zip(fields, body.strip().split(",")))
            if (not style.get("name") or len(body.split(",")) != len(fields)
                    or style.get("alignment", "2") not in list("123456789")
                    or not 0 < float(style.get("fontsize",36)) < 10000):
                raise ValueError(f"Estilo inválido na linha {n}")
            styles[style["name"]] = style
        elif key == "Dialogue" and section == "[events]":
            start = end = 0
            try:
                parts = body.lstrip().split(",", max(0, len(fields) - 1))
                row = dict(zip(fields, parts))
                if (len(parts) != len(fields) or fields[-1:] != ["text"]
                        or not {"start", "end", "style"} <= row.keys()):
                    raise ValueError(f"Evento ASS inválido na linha {n}")
                raw = row.pop("text")
                start = millis(row.pop("start"), ".ass")
                end = millis(row.pop("end"), ".ass")
                tags = OVERRIDE.findall(raw)
                if ((styles and row["style"] not in styles)
                        or not re.fullmatch(r"-?\d+", row.get("layer","0").strip())
                        or re.search(r"[{}]", OVERRIDE.sub("", raw))
                        or any(t.count("(") != t.count(")") for t in tags if "\\" in t)
                        or re.search(r"\\an(?![1-9](?!\d))", "".join(tags))):
                    raise ValueError(f"Campos ASS inválidos na linha {n}")
                style = styles.get(row["style"], {})
                for key, args in re.findall(r"\\(pos|move)\(([^)]*)\)", "".join(tags)):
                    parts = args.split(",")
                    if (len(parts) not in ((2,) if key == "pos" else (4,6))
                            or any(not re.fullmatch(r"-?\d+(?:\.\d+)?", x.strip()) for x in parts)):
                        raise ValueError(f"Coordenadas inválidas na linha {n}")
                text, art = split_art(raw)
                if art and not drawings:
                    raise ValueError(f"vector:{n}")
                alignment = re.findall(r"\\an([1-9])", "".join(tags))
                pos = alignment[-1] if alignment else style.get("alignment", "2")
                yield Cue(start, end, text, (row, tags), pos, style, canvas,
                          bool(re.search(r"\\(?:pos|move)\(", "".join(tags))), art)
            except (ValueError, IndexError) as exc:
                if errors is None:
                    raise
                errors.append(n)
                yield Cue(start, end, "", ({"style": ""}, []), "2", invalid=True)


def read(path):
    if path.suffix.lower() in (".ttml", ".imsc", ".dfxp", ".ssa"):
        import runpy
        return runpy.run_path(str(Path(__file__).with_name("screen.py")))["cues_for"](path)
    data = path.read_text(encoding="utf-8-sig")
    kind = path.suffix.lower()
    if kind == ".ass":
        cues = list(ass_events(data, drawings=True))
    elif kind in (".srt", ".vtt"):
        blocks = re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", data.strip())
        if kind == ".vtt":
            header = blocks.pop(0)
            if not re.match(r"^WEBVTT(?:\s|$)", header) or "-->" in header:
                raise ValueError("Cabeçalho WebVTT inválido")
        cues = []
        for block in blocks:
            if kind == ".vtt" and re.match(r"^(NOTE|STYLE|REGION)(\s|$)", block):
                continue
            lines = block.splitlines()
            label = lines.pop(0) if lines and "-->" not in lines[0] else ""
            match = lines and re.fullmatch(r"(\S+)\s+-->\s+(\S+)(.*)", lines.pop(0))
            if not match or any("-->" in line for line in lines):
                raise ValueError(f"Bloco inválido {len(cues) + 1}")
            a, b, settings = match.groups()
            raw = "\n".join(lines)
            controls = (label, settings, MARKUP.findall(raw), OVERRIDE.findall(raw))
            if not markup_ok(controls[2]) or (kind == ".vtt" and not vtt_settings(settings)):
                raise ValueError(f"Marcação ou configuração inválida no evento {len(cues)+1}")
            text = html.unescape(MARKUP.sub("", OVERRIDE.sub("", raw)))
            yield_pos = re.search(r"\bline:(\S+)", settings)
            cues.append(Cue(millis(a, kind), millis(b, kind), text, controls,
                            yield_pos[1] if yield_pos else "2"))
    else:
        raise ValueError("Forneça .srt, .vtt ou .ass")
    if not cues:
        raise ValueError("Legenda sem eventos")
    return cues


def markup_ok(tags):
    stack = []
    for tag in tags:
        found = re.match(r"<(/?)([a-z]+)", tag.lower())
        if not found:
            continue
        if found[1]:
            if not stack or stack.pop() != found[2]:
                return False
        else:
            stack.append(found[2])
    return all(name in ("v", "lang") for name in stack)


def vtt_settings(settings):
    seen = set()
    for token in settings.split():
        key, _, value = token.partition(":")
        if not value or key in seen or key not in {"line","size","align","position","vertical","region"}:
            return False
        seen.add(key)
        if key == "align" and value not in ("start","center","end","left","right"):
            return False
        if key == "vertical" and value not in ("rl","lr"):
            return False
        if key == "position" and not re.fullmatch(
                r"\d+(?:\.\d+)?%(?:,(?:line-left|center|line-right|auto))?", value):
            return False
        if key == "size" and not value.endswith("%"):
            return False
        if key == "line" and not re.fullmatch(
                r"(?:auto|-?\d+|\d+(?:\.\d+)?%)(?:,(?:start|center|end))?", value):
            return False
        if key in ("line", "position", "size") and value.split(",")[0].endswith("%"):
            number = value.split(",")[0][:-1]
            if not re.fullmatch(r"\d+(?:\.\d+)?", number) or float(number) > 100:
                return False
    return True


def box(cue, time):
    tags = "".join(cue.controls[1])
    size = float(cue.style.get("fontsize", 36))
    sizes = re.findall(r"\\fs(\d+(?:\.\d+)?)", tags)
    if sizes:
        size = float(sizes[-1])
    lines = cue.text.splitlines() or [""]
    width = max(map(len, lines)) * size * .58
    height = len(lines) * size * 1.15
    col, row = (int(cue.position)-1) % 3, (int(cue.position)-1) // 3
    x, y = (20, cue.canvas[0]/2, cue.canvas[0]-20)[col], (cue.canvas[1]-20, cue.canvas[1]/2, 20)[row]
    loc = re.search(r"\\(pos|move)\(([^)]*)\)", tags)
    if loc:
        coords = [float(t) for t in loc[2].split(",")]
        x, y = coords[:2]
        if loc[1] == "move":
            start, end = coords[4:] or (0, cue.end-cue.start)
            p = max(0, min(1, (time-cue.start-start)/max(1, end-start)))
            x += (coords[2]-x)*p
            y += (coords[3]-y)*p
    x -= width*col/2
    y -= height*(2-row)/2
    return x, y, x+width, y+height


def intersects(a, b):
    return max(a[0], b[0]) < min(a[2], b[2]) and max(a[1], b[1]) < min(a[3], b[3])


def simultaneous(cues, lengths, policy, add, render):
    active, group = [], []
    pairs = 0

    def finish():
        if len(group) < 2:
            return
        start = cues[group[0]-1].start
        duration = max(cues[i-1].end for i in group)-start
        speed = sum(lengths[i-1] for i in group)*1000/duration
        if speed > policy["cps"]:
            add(group[0], "combined_cps", dict(cues=group, cps=round(speed, 2)))

    for i,c in sorted(enumerate(cues, 1), key=lambda p: p[1].start):
        if graphic_only(c) or c.end <= c.start:
            continue
        active = [(j,d) for j,d in active if d.end > c.start]
        if not active:
            finish()
            group = []
        group.append(i)
        if len(active) > 64:
            add(i, "dense", len(active), True)
            active = active[-64:] + [(i,c)]
            continue
        for j,d in active:
            placed = c.placed or d.placed
            if placed or render:
                end = min(d.end,c.end)
                if render:
                    pairs += 1
                    if pairs > 250:
                        if pairs == 251:
                            add(i, "render_budget", pairs)
                        continue
                    hit = render(j, i, c.start, end)
                else:
                    times = [c.start+(end-c.start)*k/20 for k in range(21)]
                    hit = any(intersects(box(c,t), box(d,t)) for t in times)
                if hit:
                    add(i, "collision", j)
            if not placed and d.position == c.position:
                add(i, "overlap", j)
        active.append((i,c))
    finish()


def editorial(cues, source, glossary, add):
    if not isinstance(glossary, dict) or any(
            not term.strip() or not isinstance(forms, list) or not forms
            or not all(isinstance(f, str) and f.strip() for f in forms)
            for term, forms in glossary.items()):
        raise ValueError("Glossário inválido")
    if glossary and not source:
        raise ValueError("O glossário exige a fonte")
    if not source or len(cues) != len(source):
        return
    def clean(text):
        return " ".join(unicodedata.normalize("NFC", text).casefold().split())

    def label(text):
        return re.findall(r"(?m)^[-– ]*(?:\[[^]\n]+\]|（[^）\n]+）)(?=\s*\S)", text)

    def match(text, term):
        token = clean(term)
        if re.search(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", token):
            return token in clean(text)
        return bool(re.search(r"(?<!\w)"+re.escape(token)+r"(?!\w)", clean(text)))

    aliases = {}
    for term, forms in glossary.items():
        for form in forms:
            aliases.setdefault(clean(form), set()).add(clean(term))

    for i, (ref, cue) in enumerate(zip(source, cues), 1):
        a, b = ref.text, cue.text
        if len(label(a)) > len(label(b)):
            add(i, "speaker", i)
        if i > 1 and clean(b) == clean(cues[i-2].text) and clean(a) != clean(source[i-2].text):
            add(i, "duplicate", i-1)
        if a.rstrip().endswith(("…", "...")) and not b.rstrip().endswith(("…", "...", "—")):
            add(i, "pause", i)
        for term, forms in glossary.items():
            if not match(a, term):
                continue
            def present(text):
                return any(match(text,f) for f in forms)
            if not present(b):
                add(i, "term", term)
            if (i > 1 and cues[i-2].end <= cue.start and present(cues[i-2].text)
                    and not any(match(source[i-2].text,key)
                                for f in forms for key in aliases[clean(f)])):
                add(i-1, "anticipation", term)


def renderer(path, executable):
    import subprocess
    import tempfile

    if path.suffix.lower() != ".ass":
        raise ValueError("Forneça um arquivo ASS")
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    events = [line for line in lines if line.startswith("Dialogue:")]
    header = "\n".join(line for line in lines if not line.startswith("Dialogue:"))
    import shutil
    exe = shutil.which(str(executable)) or str(Path(executable).resolve())

    def boxes(index, start, end):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/"cue.ass").write_text(header+"\n"+events[index-1]+"\n", encoding="utf8")
            cmd = [exe, "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                   f"color=black:s=1280x720:r=25:d={(end-start)/1000}",
                   "-vf", f"settb=1/1000,setpts=PTS+{start},ass=cue.ass,"
                   "bbox=min_val=32,metadata=print:file=-", "-f", "null", "-"]
            result = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=60)
            if result.returncode:
                raise ValueError(result.stderr.decode("utf8","replace")[-500:])
            frames = {}
            for part in result.stdout.decode().split("frame:")[1:]:
                coords = dict(re.findall(r"bbox\.([xy][12])=(\d+)", part))
                if len(coords) == 4:
                    frames[int(part.split()[0])] = tuple(int(coords[k]) for k in ("x1","y1","x2","y2"))
            if not frames:
                raise ValueError("Nenhum pixel visível no ASS")
            return frames

    def collision(i, j, start, end):
        try:
            a, b = boxes(i,start,end), boxes(j,start,end)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Tempo do FFmpeg esgotado") from exc
        return any(intersects(a[t], b[t]) for t in a.keys() & b.keys())
    return collision


def audit(cues, profile, source=None, glossary=None, render=None, **limits):
    width, speed, low, high = PROFILES[profile]
    policy = dict(width=width, cps=speed, min_ms=low, max_ms=high, lines=2)
    policy.update({k: v for k, v in limits.items() if v is not None})
    if min(policy.values()) <= 0 or policy["min_ms"] > policy["max_ms"]:
        raise ValueError("Limites inválidos")
    issues, lengths = [], []

    def add(i, code, value, error=False):
        issues.append(dict(cue=i, start_ms=cues[i-1].start if i else None,
                           code=code, value=value, error=error))

    if source is not None and len(source) != len(cues):
        add(0, "count", len(source), True)
    for i, cue in enumerate(cues, 1):
        duration = cue.end - cue.start
        if graphic_only(cue):
            lengths.append(0)
            if duration <= 0:
                add(i, "interval", duration, True)
            if source is not None and i <= len(source) and cue != source[i-1]:
                add(i, "graphics", i, True)
            continue
        lines = unicodedata.normalize("NFC", cue.text).split("\n")
        sizes = [sum(unicodedata.category(c) != "Cf" for c in line) for line in lines]
        lengths.append(sum(sizes))
        if not any(not c.isspace() and unicodedata.category(c) != "Cf" for c in cue.text):
            add(i, "empty", 0, True)
        if duration <= 0:
            add(i, "interval", duration, True)
        else:
            if not policy["min_ms"] <= duration <= policy["max_ms"]:
                add(i, "duration_ms", duration)
            cps = sum(sizes) * 1000 / duration
            if cps > policy["cps"]:
                add(i, "cps", round(cps, 2))
        if len(lines) > policy["lines"]:
            add(i, "lines", len(lines))
        if max(sizes) > policy["width"]:
            add(i, "width", max(sizes))
        if i > 1 and cue.start < cues[i-2].start:
            add(i, "order", i-1)
        if source is not None and i <= len(source):
            ref = source[i-1]
            if (cue.start, cue.end) != (ref.start, ref.end):
                add(i, "timing", [ref.start, ref.end], True)
            if cue.controls != ref.controls or cue.position != ref.position or cue.art != ref.art:
                add(i, "controls", i, True)

            if cue.style != ref.style or cue.canvas != ref.canvas:
                add(i, "style", i, True)
            bidi = r"[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]"
            if re.findall(bidi, cue.text) != re.findall(bidi, ref.text):
                add(i, "direction", i, True)
    if any(c.art for c in cues) and not any(not graphic_only(c) for c in cues):
        add(0, "no_text", len(cues))
    editorial(cues, source, {} if glossary is None else glossary, add)
    simultaneous(cues, lengths, policy, add, render)
    return dict(profile=profile, limits=policy, events=len(cues),
                errors=sum(item["error"] for item in issues),
                counts=Counter(item["code"] for item in issues), issues=issues)


def digest(path):
    import hashlib
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
        return h.hexdigest()


ROLES = ("draft", "meaning", "literary", "omissions")
PRIORITY = {"plot": 1, "emotion": 1, "humor": 2, "info": 3, "decor": 4}


def detail(value):
    return filled(value) and len(value.strip()) >= 12 and len(set(value.casefold())) >= 5


def probe_media(source, exe):
    import subprocess
    if not exe:
        return dict(video=False, audio=None, decoded=False)
    proc = subprocess.run([str(exe), "-nostdin", "-hide_banner", "-xerror", "-i", str(source),
                           "-map", "0:v:0", "-map", "0:a?", "-t", "2", "-f", "null", "-"],
                          capture_output=True, timeout=90)
    log = proc.stderr.decode("utf8", "replace").split("Stream mapping:")[0]
    m = re.search(r"Duration: (\d+):(\d+):(\d+)\.(\d\d)", log)
    duration = sum(int(n)*s for n, s in zip(m.groups(), (3600000, 60000, 1000, 10))) if m else None
    tracks = re.findall(r"Stream #(0:\d+)[^\n]*?: Audio:", log)
    return dict(video="Video:" in log, audio=tracks, duration_ms=duration,
                decoded=proc.returncode == 0 and "Video:" in log)


def write_new(path, value):
    with path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")


def split_art(raw):
    """Keep vector geometry out of reading load, including mixed drawing/text events."""
    mode, pos, words, art = 0, 0, [], []
    for match in OVERRIDE.finditer(raw):
        (art if mode else words).append(raw[pos:match.start()])
        for value in re.findall(r"\\p(\d+)", match[0]):
            mode = int(value)
        pos = match.end()
    (art if mode else words).append(raw[pos:])
    path = " ".join(art).strip()
    if art:
        # Validate command arity without trying to reproduce the rasterizer.
        if not re.match(r"^[mn](?=\s|-?\d)", path):
            raise ValueError("vector:start")
        painted = False
        for command, body in re.findall(r"([mnlbspc])([^mnlbspc]*)", path):
            numbers = body.split()
            count = len(numbers)
            if (any(not re.fullmatch(r"-?(?:\d+(?:\.\d*)?|\.\d+)", v) for v in numbers)
                    or count % 2 or (command in "mn" and count != 2)
                    or (command == "c" and count) or (command in "lp" and not count)
                    or (command == "b" and (not count or count % 6))
                    or (command == "s" and count < 6)):
                raise ValueError("vector:" + command)
            painted |= command in "lbs"
        if not painted:
            raise ValueError("vector:empty")
    return re.sub(r"\\[Nn]", "\n", "".join(words)).replace(r"\h", " "), tuple(art)


def group_art(cues, groups):
    """Only declared copies with matching content and temporal support can share a count."""
    ids, taken = set(), set()
    for group in groups:
        name, main, refs = group["id"], group["main"], group["events"]
        if (not filled(name) or name in ids or not detail(group["reason"])
                or not isinstance(refs, list) or len(refs) < 2 or type(main) is not int
                or main not in refs or any(type(i) is not int or not 1 <= i <= len(cues) for i in refs)
                or len(set(refs)) != len(refs) or taken.intersection(refs)):
            raise ValueError("graphics")
        key = cues[main-1]
        if not key.text.strip() or key.invalid:
            raise ValueError("main")
        for i in refs:
            if i == main:
                continue
            cue = cues[i-1]
            if (cue.invalid or min(key.end, cue.end) <= max(key.start, cue.start)
                    or (cue.text.strip() and (cue.text != key.text or cue.start < key.start
                                             or cue.end > key.end))
                    or (not cue.text.strip() and not cue.art)):
                raise ValueError(f"graphics:{i}")
            cue.replica = main
        taken.update(refs)
        ids.add(name)


def graphic_only(cue):
    return bool(cue.invalid or cue.replica or (cue.art and not cue.text.strip()))


LAYOUT_LEVELS = ("basic", "intermediate", "advanced", "immersive", "hybrid", "custom")
LAYOUT_FEATURES = {
    "typography": 1, "masks": 2, "perspective": 2, "tracking": 2,
    "transparency": 3, "clipping": 2, "interfaces": 3, "lighting": 3,
    "secondary": 3, "karaoke": 9,
}


def layout_profile(profile, reference="", render="full"):
    if render not in ("full", "light"):
        raise ValueError("layout render")
    if profile not in LAYOUT_LEVELS or not isinstance(reference, str):
        raise ValueError("layout profile/reference")
    level = {"custom": 1, "hybrid": 3}.get(profile, LAYOUT_LEVELS.index(profile))
    return dict(version=1, profile=profile, reference=reference.strip(), render=render,
                fidelity=("readable", "balanced", "high", "maximum")[level],
                features={k: v <= level for k, v in LAYOUT_FEATURES.items()},
                validation=dict(compare=True, motion=level >= 2, preview=level >= 2))


def check_layout(config):
    if not isinstance(config, dict):
        raise ValueError("layout")
    model = layout_profile(config.get("profile"), config.get("reference"), config.get("render", "full"))
    if "render" not in config:
        model.pop("render")  # Reopen v1 evidence without rewriting its snapshot.
    if (set(config) != set(model) or type(config["version"]) is not int or config["version"] != 1
            or config["fidelity"] not in ("readable", "balanced", "high", "maximum")):
        raise ValueError("layout schema")
    for key in ("features", "validation"):
        opts = config[key]
        if (not isinstance(opts, dict) or set(opts) != set(model[key])
                or any(type(flag) is not bool for flag in opts.values())):
            raise ValueError("layout " + key)
    return config


def scene_layout(config, shot):
    check_layout(config)
    if config["profile"] != "hybrid":
        return config
    if shot.get("complexity") not in ("simple", "complex"):
        raise ValueError("hybrid complexity")
    if shot["complexity"] == "complex":
        return dict(config, profile="immersive")
    simple = layout_profile("intermediate", config["reference"])
    for key in simple["features"]:
        simple["features"][key] = config["features"][key] and (
            simple["features"][key] or key in ("secondary", "karaoke"))
    if "render" in config:
        simple["render"] = config["render"]
    else:
        simple.pop("render")
    simple["validation"] = config["validation"]
    return simple


def layout_cli(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("profile", choices=LAYOUT_LEVELS)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference", default="")
    parser.add_argument("--render", choices=("full", "light"), default="full")
    args = parser.parse_args(argv)
    try:
        write_new(args.output, layout_profile(args.profile, args.reference, args.render))
    except OSError as exc:
        parser.error(str(exc))
    return 0


def layout_review(result, ref, issues):
    config = result["plan"].get("layout")
    if config is None:
        if any(s.get("interface") and s.get("mode") == "integrated"
               for s in result["plan"].get("shots", [])):
            issues.append("interface:layout")
        if "layout" in ref:
            issues.append("layout:missing")
        return
    check_layout(config)
    if check_layout(ref.get("layout")) != config:
        issues.append("layout:changed")
    if any(s.get("mode") == "integrated" and
           s.get("interface", scene_layout(config, s)["features"]["interfaces"])
           for s in result["plan"]["shots"]):
        interface_review(result, ref.get("interface"), issues)
    checks = config["validation"]
    if checks["preview"] and ref.get("preview") != "approved":
        issues.append("layout:preview")
    for key in ("compare", "motion"):
        if checks[key] and not detail(ref.get(key)):
            issues.append("layout:" + key)
    if config["reference"].strip() and not detail(ref.get("reference")):
        issues.append("layout:reference")
    for i, shot in enumerate(result["plan"]["shots"], 1):
        options = scene_layout(config, shot)
        if shot.get("track") and options["features"]["tracking"] and not detail(ref.get("tracks", {}).get(shot["track"])):
            issues.append(f"layout:{i}:tracking")
        if result["frames"][i-1].get("layout") != options:
            issues.append(f"layout:{i}:profile")
        if shot.get("mode") == "integrated":
            reviews = ref.get("surfaces", {}).get(str(i), {})
            for feature in ("masks", "transparency", "clipping", "perspective",
                            "interfaces", "lighting", "typography"):
                if options["features"][feature] and not detail(reviews.get(feature)):
                    issues.append(f"layout:{i}:{feature}")




# ASS 1.21.1. Coordinates in plans are in script space, times in milliseconds.
ROLES_ASS = {"dialogue", "thought", "remote", "interface", "document", "title",
             "effect", "sign", "mask", "credit", "song", "background"}


def scene_map(cues, plan):
    roles, used, warnings = plan.get("styles", {}), {}, []
    for cue in cues:
        if cue.invalid:
            continue
        name = cue.controls[0]["style"]
        used[name] = cue.style
    for name, style in used.items():
        rule = roles.get(name, {})
        if rule.get("role") not in ROLES_ASS:
            warnings.append("role:" + name)
        if rule.get("role") in ("remote", "thought", "interface") and not detail(rule.get("signal")):
            warnings.append("channel:" + name)
        for key, expected in rule.get("expect", {}).items():
            if style.get(key) != str(expected):
                warnings.append(f"model:{name}:{key}")
    return used, warnings


def scene_read(path, plan):
    if path.suffix.lower() != ".ass":
        raise ValueError("ASS")
    data = path.read_text("utf-8-sig")
    errors = []
    cues = list(ass_events(data, errors, drawings=True))
    if not cues or not any(not c.invalid for c in cues):
        raise ValueError("events")
    group_art(cues, plan.get("graphics", []))
    used, warnings = scene_map(cues, plan)
    fonts, effects = set(), Counter()
    text = vectors = copies = 0
    for i, cue in enumerate(cues, 1):
        if cue.invalid:
            continue
        if cue.end <= cue.start:
            warnings.append(f"interval:{i}")
        if cue.art:
            vectors += 1
        if cue.replica:
            copies += 1
        if not graphic_only(cue):
            text += int(bool(cue.text.strip()))
            if not cue.text.strip():
                warnings.append(f"empty:{i}")
            if cue.style.get("fontname"):
                fonts.add(cue.style["fontname"])
        tags = "".join(cue.controls[1])
        fonts.update(re.findall(r"\\fn([^\\}]+)", tags))
        effects.update(set(re.findall(r"\\(move|i?clip|fr[xyz]|fa[xy]|fad[e]?|blur|t\()", tags)))
    header, rows = [], []
    for line in data.splitlines():
        (rows if line.startswith("Dialogue:") else header).append(line)
    if len(rows) != len(cues):
        raise ValueError("event index")
    result = dict(ass_sha256=digest(path), events=len(cues), invalid_lines=errors,
                  styles=used, requested_fonts=sorted(fonts), effects=effects,
                  vectors=vectors, replicas=copies, messages=text, warnings=warnings, frames=[])
    result["invalid_events"] = [i for i,c in enumerate(cues,1) if c.invalid]
    return result, cues, header, rows


def scene_pixels(frames, shot, canvas):
    """Compare 480x270 RGB samples. Coordinates refer to the ASS PlayRes."""
    w, h = canvas
    if min(w, h) <= 0 or any(len(b) != 480*270*3 for b in frames):
        raise ValueError("canvas")
    def rect(box):
        a, b, c, d = box
        if not (0 <= a < c <= w and 0 <= b < d <= h):
            raise ValueError("region")
        return a*480/w, b*270/h, c*480/w, d*270/h

    safe = rect(shot.get("safe", [0, 0, w, h]))
    surface = rect(shot["surface"]) if "surface" in shot else None
    protected = [rect(r) for r in shot.get("protect", [])]
    def inside(r):
        return r[0] <= x < r[2] and r[1] <= y < r[3]

    base, full, solo, rest = frames
    left, top, right, bottom = 480, 270, -1, -1
    hits = Counter()
    levels = []
    for i in range(0, len(base), 3):
        original = base[i:i+3]
        pixel = solo[i:i+3]
        if original == pixel or max(abs(a-b) for a,b in zip(original,pixel)) < 18:
            continue
        y, x = divmod(i//3, 480)
        left, top, right, bottom = min(left,x), min(top,y), max(right,x), max(bottom,y)
        hits["area"] += 1
        if not inside(safe):
            hits["crop"] += 1
        if surface and not inside(surface):
            hits["spill"] += 1
        if any(inside(r) for r in protected):
            hits["protected"] += 1
        if max(abs(a-b) for a,b in zip(original,rest[i:i+3])) >= 18:
            hits["overlap"] += 1
        if max(abs(a-b) for a,b in zip(full[i:i+3],rest[i:i+3])) < 18:
            hits["hidden"] += 1
        levels.append(abs(sum((a-b)*weight for a,b,weight in
                              zip(pixel,original,(0.213,0.715,0.072)))))
    flags = [k for k in ("crop","spill","protected","overlap","hidden") if hits[k]]
    bounds = None
    if not levels:
        flags.append("invisible")
    else:
        levels.sort()
        bounds = [round(left*w/480), round(top*h/270), round((right+1)*w/480),
                  round((bottom+1)*h/270)]
        if levels[len(levels)//2] < 32:
            flags.append("contrast")
    return dict(bounds=bounds, pixels=hits, median_luma_delta=round(levels[len(levels)//2],1)
                if levels else None, flags=flags)


def scene_frame(exe, video, folder, fonts, shot, cues, header, rows, index):
    import subprocess
    import shutil
    import tempfile
    import time
    ms, ids = shot["ms"], shot["events"]
    if type(ms) is not int or ms < 0 or not isinstance(ids,list) or not ids:
        raise ValueError("shot")
    active = {i for i,c in enumerate(cues,1) if not c.invalid and c.start <= ms < c.end}
    # Keep rejected lines out of the isolated target but allow libass to show them in context.
    uncertain = set()
    for i, c in enumerate(cues, 1):
        if c.invalid:
            if c.start <= ms < c.end:
                uncertain.add(i)
    if any(type(i) is not int or i not in active for i in ids):
        raise ValueError(f"inactive:{ms}")
    target = set(ids) | {i for i in active if cues[i-1].replica in ids}
    active |= uncertain
    canvas = cues[ids[0]-1].canvas
    exe = shutil.which(str(exe)) or str(exe.resolve())
    frame = folder/f"{index:04}-{ms}"
    frame.mkdir()
    logs, timings = [], {}
    def run(args, cwd):
        start = time.monotonic()
        proc = subprocess.run([exe, "-nostdin", "-hide_banner", "-n", *args], cwd=cwd,
                              capture_output=True, timeout=90)
        logs.extend(proc.stderr.decode("utf8", "replace").splitlines())
        if proc.returncode:
            raise ValueError("\n".join(logs[-4:]))
        return proc.stdout, round(1000*(time.monotonic()-start))

    with tempfile.TemporaryDirectory(dir=frame) as work:
        tmp = Path(work)
        if fonts:
            (tmp/"fonts").mkdir()
            for j, f in enumerate(sorted(fonts.iterdir())):
                if f.is_file() and not f.is_symlink() and f.suffix.lower() in (".ttf",".otf",".ttc"):
                    shutil.copyfile(f, tmp/"fonts"/(str(j)+f.suffix))
        source = frame/"source.png"
        _, timings["seek"] = run(["-ss",str(ms/1000),"-i",str(video.resolve()),
                                   "-map","0:v:0","-frames:v","1",str(source)], tmp)
        samples = []
        for name, members in [("base",set()),("full",active),("solo",target),("rest",active-target)]:
            vf = "[0:v]settb=1/1000,setpts=PTS-STARTPTS+"+str(ms)
            if members:
                file = name+".ass"
                (tmp/file).write_text("\n".join(header+[rows[n-1] for n in sorted(members)])+"\n","utf8")
                vf += ",ass="+file+(":fontsdir=fonts" if fonts else "")
            args = ["-i",str(source)]
            if name != "base":
                vf += ",split=2[view][small];[small]scale=480:270,format=rgb24[rgb]"
                args += ["-filter_complex",vf,"-map","[view]","-frames:v","1",str(frame/(name+".png"))]
            else:
                args += ["-filter_complex",vf+",scale=480:270,format=rgb24[rgb]"]
            raw, timings[name] = run(args+["-map","[rgb]","-frames:v","1","-f","rawvideo","-"],tmp)
            samples.append(raw)
        run(["-i",str(frame/"full.png"),"-vf","scale=480:-2,format=gray",
             "-frames:v","1",str(frame/"phone.png")],tmp)
    metrics = scene_pixels(samples, shot, canvas)
    selected = sorted(set(line.split("fontselect: ",1)[1] for line in logs if "fontselect: " in line))
    failures = sorted(set(line.split("] ",1)[-1] for line in logs if "glyph 0x" in line.lower()
                          or "failed to find" in line.lower()))
    if failures:
        metrics["flags"].append("font")
    for face in shot.get("faces", []):
        if not any(face.casefold() in row.split("->")[-1].casefold() for row in selected):
            metrics["flags"].append("face:" + face)
    if uncertain:
        metrics["flags"].append("invalid_context")
    metrics.update(ms=ms, active=len(active), events=ids, selected_fonts=selected,
                   font_warnings=failures, elapsed_ms=timings, folder=frame.name,
                   files={p.name:digest(p) for p in sorted(frame.glob("*.png"))})
    return metrics


def scene_run(path, folder, plan, video=None, exe=None, fonts=None):
    if "layout" in plan:
        check_layout(plan["layout"])
        for shot in plan.get("shots", []):
            scene_layout(plan["layout"], shot)
    result, cues, header, rows = scene_read(path, plan)
    shots = plan.get("shots", [])
    if not isinstance(shots, list) or (shots and not (video and exe)):
        raise ValueError("shots: --video --ffmpeg")
    folder = folder.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    result.update(plan=plan, video_sha256=digest(video) if video else None)
    result["font_files"] = {p.name:digest(p) for p in fonts.iterdir() if p.is_file()
                            and not p.is_symlink() and p.suffix.lower() in (".otf",".ttf",".ttc")} if fonts else {}
    tracks = {}
    for index, shot in enumerate(shots,1):
        frame = scene_frame(exe,video,folder,fonts,shot,cues,header,rows,index)
        if "layout" in plan:
            frame["layout"] = scene_layout(plan["layout"], shot)
        result["frames"].append(frame)
        if shot.get("priority") not in PRIORITY:
            frame["flags"].append("priority")
        if shot.get("mode") not in ("integrated","adjacent","margin"):
            frame["flags"].append("placement")
        if shot.get("mode") == "integrated" and not shot.get("surface"):
            frame["flags"].append("surface")
        if not detail(shot.get("choice")):
            frame["flags"].append("layout")
        if shot.get("track"):
            tracks.setdefault(shot["track"],[]).append((shot["ms"],shot.get("surface")))
        for flag in frame["flags"]:
            result["warnings"].append(f"{index}:{flag}")
    for track, points in tracks.items():
        if len(set(ms for ms,_ in points)) < 3 or any(not surface for _,surface in points):
            result["warnings"].append("track:"+track)
    if not shots:
        result["warnings"].append("no_frames")
    write_new(folder/"scene.json",result)
    return result


def scene_cli(argv):
    import subprocess
    p = argparse.ArgumentParser()
    p.add_argument("ass",type=Path)
    p.add_argument("folder",type=Path)
    for opt in ("plan","video","ffmpeg","fonts","layout"):
        p.add_argument("--"+opt,type=Path)
    args = p.parse_args(argv)
    try:
        plan = json.loads(args.plan.read_text("utf-8-sig")) if args.plan else {}
        if args.layout:
            config = check_layout(json.loads(args.layout.read_text("utf-8-sig")))
            if "layout" in plan and plan["layout"] != config:
                raise ValueError("layout conflict")
            plan["layout"] = config
        result = scene_run(args.ass,args.folder,plan,args.video,args.ffmpeg,args.fonts)
        print(json.dumps(dict(events=result["events"], invalid=len(result["invalid_lines"]),
                              warnings=len(result["warnings"]), frames=len(result["frames"]),
                              sha256=digest(args.folder/"scene.json"))))
        return 1 if result["invalid_lines"] else 0
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, subprocess.SubprocessError) as exc:
        p.error(str(exc))


def scene_evidence(root, data, issues):
    ref = data.get("scene")
    try:
        name = ref["folder"]
        if not re.fullmatch(r"[\w-]+",name):
            raise ValueError("folder")
        folder = root/name
        path = folder/"scene.json"
        if (path.resolve() != root.resolve()/name/"scene.json" or digest(path) != ref["sha256"]):
            raise ValueError("hash")
        result = json.loads(path.read_bytes())
        if (result["invalid_lines"] or not result["frames"]
                or result["ass_sha256"] != data["output_sha256"]
                or result["video_sha256"] != data["source_sha256"]
                or result["plan"].get("graphics",[]) != data.get("graphics",[])
                or not detail(ref.get("review"))):
            raise ValueError("evidence")
        for frame in result["frames"]:
            if not re.fullmatch(r"\d+-\d+",frame["folder"]):
                raise ValueError("frame")
            for file in ("source.png","full.png","solo.png","rest.png","phone.png"):
                image = folder/frame["folder"]/file
                if image.resolve() != folder.resolve()/frame["folder"]/file or digest(image) != frame["files"][file]:
                    raise ValueError("image")
        layout_review(result, ref, issues)
        for warning in result["warnings"]:
            if not detail(ref.get("decisions",{}).get(warning)):
                issues.append("scene:"+warning)
    except (OSError, ValueError, KeyError, IndexError, AttributeError, TypeError):
        issues.append("scene_evidence")


def prepare(source, root, exe, still=False):
    probe = {"image": True} if still else probe_media(source, exe)
    info = dict(source_sha256=digest(source), probe=probe)
    root.mkdir(parents=True, exist_ok=False)
    write_new(root/"session.json", info)
    for name in (*ROLES, "technical", "editorial", "sealed", "versions"):
        (root/name).mkdir()
    write_new(root/"technical"/"progress.json", {"batches": []})
    return info


def check_report(row, role, source_hash):
    person = row["agent"].strip().casefold()
    labels = {*ROLES, "redacao", "redação", "sentido", "literaria", "literária", "omissoes",
              "omissões", "translator", "reviewer", "auditor"}
    if (not person or person in labels or row["source_sha256"] != source_hash or
            not detail(row["finding"]) or row.get("exposed") is not False):
        raise ValueError("review:" + role)
    if role == "omissions" and not isinstance(row["measurements"], dict):
        raise ValueError("measurements")
    return person


def freeze(root, role):
    session = json.loads((root/"session.json").read_bytes())
    path = root/role/"report.json"
    row = json.loads(path.read_bytes())
    check_report(row, role, session["source_sha256"])
    target = root/"sealed"/(role+".json")
    write_new(target, row)
    return dict(role=role, sha256=digest(target))


def evidence(root, data, issues):
    rows, people, findings = {}, set(), set()
    for role in ROLES:
        try:
            path = root/"sealed"/(role+".json")
            raw = path.read_bytes()
            import hashlib
            if hashlib.sha256(raw).hexdigest() != data["seals"][role]:
                raise ValueError(role)
            row = json.loads(raw)
            person = check_report(row, role, data["source_sha256"])
            if (person in people or row["finding"].strip() in findings
                    or row["agent"] != data["reviewers"][ROLES.index(role)]):
                raise ValueError(role)
            rows[role] = row
            people.add(person)
            findings.add(row["finding"].strip())
        except (AttributeError, OSError, ValueError, TypeError, IndexError, KeyError):
            issues.append("seal:" + role)
    if not detail(data.get("final_review")) or data.get("reviewed_sha256") != data["output_sha256"]:
        issues.append("final_evidence")
    return rows.get("omissions", {}).get("measurements", {})


def overlap(a, b, selected):
    cursor, common, shown = -1, 0, 0
    for cue in sorted(selected, key=lambda c: c.start):
        left = max(cursor, cue.start)
        shown += max(0, cue.end-left)
        common += max(0, min(cue.end, b)-max(a, left))
        cursor = max(cursor, cue.end)
    return dict(source=[a, b], display=[[c.start, c.end] for c in selected],
                common_ms=common, source_pct=100*common/(b-a), display_pct=100*common/max(1, shown))


def decisions(qa, data, links, issues):
    required = {}
    for warning in qa["issues"]:
        code = f"{warning['code']}:{warning['cue']}"
        required[code] = [warning["cue"]]
    for peak in qa["peaks"]:
        peak["duration_ms"] = peak["end"] - peak["start"]
        peak["priority"] = min((PRIORITY[k] for n in peak["events"] for k in links.get(n, [])),
                               default=3)
        peak["excess_chars"] = round((peak["cps"]-qa["limits"]["cps"])*peak["duration_ms"]/1000, 2)
        required[f"peak:{peak['start']}-{peak['end']}"] = peak["events"]
    qa["over_limit_ms"] = sum(p["duration_ms"] for p in qa["peaks"])
    qa["review_order"] = [p["start"] for p in sorted(qa["peaks"],
                          key=lambda x: (x["priority"], -x["excess_chars"]))]
    for code in required:
        if not detail(data.get("decisions", {}).get(code)):
            issues.append("decision:" + code)
    qa["required_decisions"] = required


def archive(root, output, inventory, result):
    import shutil
    import tempfile
    base = root/"versions"
    expected = digest(output)
    if "output_sha256" not in result["blockers"] and expected != inventory["output_sha256"]:
        raise ValueError("changed output")
    folder = Path(tempfile.mkdtemp(prefix=expected[:12]+"-", dir=base))
    copy = folder/("delivery"+output.suffix)
    shutil.copyfile(output, copy)
    if digest(copy) != expected:
        raise ValueError("archive")
    write_new(folder/"inventory.json", inventory)
    write_new(folder/"result.json", result)
    return folder.name


def retry_ocr(exe, ocr, frame, languages, force=False):
    import subprocess
    cmd = [str(ocr), str(frame), "stdout", "-l", languages, "--psm", "11"]
    first = subprocess.run(cmd, capture_output=True, timeout=60)
    text = first.stdout.decode("utf8", "replace").strip()
    row = dict(ocr=text)
    if force or first.returncode or len(text) < 4:
        filtered = subprocess.run([str(exe), "-nostdin", "-v", "error", "-i", str(frame),
                                   "-vf", "format=gray,eq=contrast=1.6,scale=iw*2:ih*2,transpose=1",
                                   "-frames:v", "1", "-c:v", "png", "-f", "image2pipe", "-"],
                                  check=True, capture_output=True, timeout=60)
        alt = subprocess.run([str(ocr), "stdin", "stdout", "-l", languages, "--psm", "6"],
                             input=filtered.stdout, capture_output=True, timeout=60)
        row.update(ocr_retry=alt.stdout.decode("utf8", "replace").strip(),
                   manual=True, ocr_status=[first.returncode, alt.returncode])
    return row


def scan(source, folder, exe, ocr=None, languages="jpn+eng", start=0, end=None, focus=False):
    import subprocess
    if start < 0 or (focus and end is None) or (end is not None and end <= start):
        raise ValueError("start_ms/end_ms")
    seek = ["-ss", str(start / 1000)] if start else []
    limit = ["-t", str((end-start)/1000)] if end is not None else []
    folder.mkdir(parents=True, exist_ok=False)
    select = (r"select=isnan(prev_selected_t)+gt(scene\,0.25)+gte(t-prev_selected_t\,0.5)"
              r"+gt(scene\,0.04)*gte(t-prev_selected_t\,0.12),showinfo")
    if focus:
        select = "showinfo"
    with (folder / "scan.log").open("wb") as log:
        subprocess.run([str(exe), "-nostdin", "-hide_banner", "-n", *seek, *limit, "-i", str(source),
                        "-map", "0:v:0", "-vf", select, "-vsync", "vfr", "-q:v", "2",
                        str(folder / "%07d.jpg")], stderr=log, stdout=subprocess.DEVNULL, check=True)
    count = 0
    with (folder / "scan.log").open(encoding="utf8", errors="replace") as log, \
            (folder / "index.jsonl").open("x", encoding="utf8") as out:
        for line in log:
            match = re.search(r"Parsed_showinfo.*?\bn:\s*(\d+).*?pts_time:\s*([-\d.e+]+)", line)
            if not match:
                continue
            count += 1
            frame = folder / f"{count:07}.jpg"
            if not frame.is_file():
                raise ValueError(frame.name)
            row = dict(frame=frame.name, ms=start+round(float(match[2])*1000))
            if ocr:
                row.update(retry_ocr(exe, ocr, frame, languages, force=focus))
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
    if not count or count != len(list(folder.glob("*.jpg"))):
        raise ValueError("index.jsonl")
    return dict(frames=count, index=str(folder / "index.jsonl"), source_sha256=digest(source))


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def span(a, b, total):
    return type(a) is int and type(b) is int and 0 <= a < b <= total


def coverage(rows, total):
    if not isinstance(rows, list):
        raise ValueError("intervals")
    gaps, cursor = [], 0
    for a, b, note in sorted(rows):
        if not span(a, b, total) or not filled(note):
            raise ValueError("interval")
        if a > cursor:
            gaps.append([cursor, a])
        cursor = max(b, cursor)
    if cursor < total:
        gaps.append([cursor, total])
    covered = total-sum(b-a for a, b in gaps)
    return dict(gaps=gaps, covered=covered, total=total, percent=100*covered/total)


def reading_peaks(cues, limit):
    changes, active = [], {}
    for i, cue in enumerate(cues, 1):
        if not graphic_only(cue) and cue.end > cue.start:
            changes.extend([(cue.start, 1, i), (cue.end, 0, i)])
    from itertools import islice
    previous, peaks, rate = 0, [], 0
    for t, opening, i in sorted(changes):
        if len(active) <= 65:
            rate = sum(active.values())
        if t > previous and len(active) > 1 and rate > limit:
            peaks.append(dict(start=previous, end=t, events=sorted(islice(active,65)), cps=round(rate, 2)))
            if len(active) > 65:
                peaks[-1]["active_count"] = len(active)
        if opening:
            cue = cues[i-1]
            visible = unicodedata.normalize("NFC", cue.text)
            size = sum(c not in "\r\n" and unicodedata.category(c) != "Cf" for c in visible)
            active[i] = size * 1000 / (cue.end - cue.start)
            rate += active[i]
        else:
            rate -= active.pop(i)
        previous = t
    return peaks


def visual_report(data, source, output, profile, exe=None, root=None):
    issues, linked, ids = [], set(), set()
    still = profile == "image"
    total = 1 if still else data["duration_ms"]
    if type(total) is not int or total < 1:
        raise ValueError("duration_ms")
    for key, path in (("source_sha256", source), ("output_sha256", output)):
        if not path.stat().st_size or data.get(key) != digest(path):
            issues.append(key)
    if still and source.suffix.lower() not in {".jpg",".jpeg",".png",".webp",".avif",".bmp",".tiff",".tif",".svg",".ora",".psd"}:
        raise ValueError("image")
    if source.resolve() == output.resolve():
        raise ValueError("output")
    if not still and source.suffix.lower() in {".txt", ".md", ".epub", ".docx", ".srt", ".ass", ".vtt"}:
        raise ValueError("video")
    silent = not still and filled(data.get("no_audio_reason"))
    if not still:
        probe = probe_media(source, exe)
        if not probe["decoded"] or not probe.get("duration_ms") or abs(total-probe["duration_ms"]) > 10:
            issues.append("media_probe")
        tracks = probe.get("audio")
        if silent and (not probe["decoded"] or tracks != [] or not detail(data["no_audio_reason"])):
            issues.append("audio_track")
            silent = False
        if not silent and tracks is not None and str(data.get("audio_track", "")).split(" ")[0] not in tracks:
            issues.append("audio_track")
        if not silent and not detail(data.get("listening_test")):
            issues.append("listening_test")
    people = data["reviewers"]
    if (not isinstance(people, list) or len(people) != 4 or not all(map(filled, people))
            or len({s.strip().casefold() for s in people}) != 4):
        issues.append("reviewers")
    if root is None:
        root = output.parent
    if not (root/"session.json").is_file():
        issues.append("prepare")
    else:
        session = json.loads((root/"session.json").read_bytes())
        if session.get("source_sha256") != data.get("source_sha256"):
            issues.append("session_source")
    measures = evidence(root, data, issues)
    timings, owners, links, priorities = {}, {}, {}, {}
    required = ["unit", "independent_report", "final_review", "technical_check", "layout_check"]
    if not still:
        required += ["duration_evidence", "simultaneous_check"]
        if not silent:
            required.append("audio_track")
    issues.extend(key for key in required if not filled(data.get(key)))
    for key in ("technical_check", "layout_check", "independent_report", "simultaneous_check"):
        if key in required and not detail(data.get(key)):
            issues.append(key + ":detail")
    ranges = {}
    for key in ["raw", "omissions", "rendered", "text"] + ([] if still or silent else ["listened"]):
        ranges[key] = coverage(data.get(key, []), total)
        if ranges[key]["gaps"]:
            issues.append(key)
    if not isinstance(data["items"], list):
        raise ValueError("items")
    if not data["items"] and not filled(data.get("empty_reason")):
        issues.append("empty_reason")
    if not isinstance(data["pending"], list):
        raise ValueError("pending")
    if data["pending"]:
        issues.append("pending")
    cues = [] if still else read(output)
    qa = None
    if not still:
        is_ass = output.suffix.lower() == ".ass"
        if is_ass:
            group_art(cues, data.get("graphics", []))
        large = is_ass and sum(not graphic_only(c) for c in cues) > 2000
        if is_ass and (large or data.get("scene") is not None or data.get("graphics")
                       or any(c.art for c in cues) or any(c.placed for c in cues)):
            scene_evidence(root, data, issues)
        qa = audit(cues, profile, render=renderer(output, exe) if exe and is_ass and not large else None)
        if is_ass and qa["counts"].get("render_budget") and not data.get("scene"):
            issues.append("scene_evidence")
        if not cues or qa["errors"] or any(c.end > total for c in cues):
            issues.append("technical")
        qa["peaks"] = reading_peaks(cues, qa["limits"]["cps"])
        if qa["counts"].get("dense"):
            issues.append("peak_capacity")
    counts = Counter()
    for item in data["items"]:
        key = item["id"]
        if not filled(key) or key in ids:
            raise ValueError("id")
        ids.add(key)
        if not all(filled(item.get(k)) for k in ("original", "position", "proof")):
            issues.append(key + ":evidence")
        if item["kind"] not in ("plot", "emotion", "humor", "info", "decor"):
            raise ValueError(key + ":kind")
        a, b = (0, 1) if still else item["range"]
        if not span(a, b, total):
            raise ValueError(key + ":range")
        priorities[key] = PRIORITY[item["kind"]]
        measurement = measures.get(key, {})
        if (not isinstance(measurement, dict) or not filled(measurement.get("first"))
                or measurement.get("original") != item["original"]
                or (not still and (measurement.get("range") != [a, b] or not filled(measurement.get("last"))))):
            issues.append(key + ":measurement")
        state = item["state"]
        counts[state] += 1
        if state == "skip":
            if item["kind"] != "decor" or not detail(item.get("reason")):
                issues.append(key + ":skip")
            continue
        if state == "keep":
            if item.get("basis") not in ("already_readable", "nonverbal", "proper_name"):
                issues.append(key + ":basis")
            if not detail(item.get("reason")) or not filled(item.get("equivalent")):
                issues.append(key + ":keep")
            continue
        if state != "translated" or not filled(item.get("translation")):
            issues.append(key + ":pending")
            continue
        if item.get("document") or (not still and len(item["translation"]) >= 80):
            if (not all(detail(item.get(k)) for k in ("live_text", "pause_text", "choice_reason"))
                    or item["live_text"].strip() == item["pause_text"].strip()):
                issues.append(key + ":alternatives")
        if still:
            if not filled(item.get("region")):
                issues.append(key + ":region")
            continue
        refs = item["events"]
        if not isinstance(refs, list) or not refs or any(type(i) is not int or not 1 <= i <= len(cues)
                                                       for i in refs) or len(set(refs)) != len(refs):
            issues.append(key + ":events")
            continue
        selected = [cues[i-1] for i in refs]
        if any(graphic_only(c) for c in selected):
            issues.append(key + ":graphic_reference")
        linked.update(refs)
        timings[key] = stats = overlap(a, b, selected)
        if min(stats["source_pct"], stats["display_pct"]) < 70 and not detail(item.get("timing_reason")):
            issues.append(key + ":overlap")
        for n in refs:
            links.setdefault(n, []).append(item["kind"])
            if n in owners:
                other = owners[n]
                if (not detail(item.get("group_reason")) or item.get("group_reason") != other.get("group_reason")
                        or other["events"] != refs):
                    issues.append(f"duplicate:{n}")
            owners[n] = item
        if (any(c.end <= a or c.start >= b for c in selected)
                or any(x.start > y.start for x, y in zip(selected, selected[1:]))):
            issues.append(key + ":timing")
        if " ".join(" ".join(c.text for c in selected).split()) != " ".join(item["translation"].split()):
            issues.append(key + ":text")
    for missing in sorted(set(measures)-ids):
        issues.append(missing + ":unmapped")
    if not still:
        decisions(qa, data, links, issues)
    if output.suffix.lower() == ".ass" and not still:
        styles = data.get("sign_styles", ["Placa", "Sign", "Signs"])
        if not isinstance(styles, list) or not styles or not all(map(filled, styles)):
            raise ValueError("sign_styles")
        for i, cue in enumerate(cues, 1):
            if not graphic_only(cue) and cue.controls[0]["style"] in styles and i not in linked:
                issues.append(f"unlinked:{i}")
    if still:
        qa = dict(evidence=data.get("technical_check"), layout=data.get("layout_check"))
    return dict(unit=data.get("unit"), visual={k: ranges[k] for k in ("raw", "omissions", "rendered")},
                inventory=dict(counts), timings=timings, priorities=priorities,
                text=ranges["text"], audio=ranges.get("listened"),
                technical=qa, pending=data["pending"], blockers=issues, ready_for_review=not issues)


def visual_main(argv):
    import subprocess
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["scan", "visual", "prepare", "freeze"])
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--focus", action="store_true")
    p.add_argument("--inventory", type=Path)
    p.add_argument("--layout", type=Path)
    p.add_argument("--profile", choices=[*PROFILES, "image"])
    p.add_argument("--ffmpeg", type=Path)
    p.add_argument("--ocr", type=Path)
    p.add_argument("--languages", default="jpn+eng")
    p.add_argument("--start-ms", type=int, default=0)
    p.add_argument("--end-ms", type=int)
    args = p.parse_args(argv)
    try:
        if args.layout and (args.action != "visual" or args.profile == "image"
                            or args.output.suffix.lower() != ".ass"):
            raise ValueError("layout: visual ASS")
        if args.action == "prepare":
            if not args.profile:
                p.error("--profile")
            result = prepare(args.source, args.output, args.ffmpeg, args.profile == "image")
        elif args.action == "freeze":
            if str(args.output) not in ROLES:
                p.error("draft / meaning / literary / omissions")
            result = freeze(args.source, str(args.output))
        elif args.action == "scan":
            if not args.ffmpeg:
                p.error("--ffmpeg")
            result = scan(args.source, args.output, args.ffmpeg, args.ocr, args.languages,
                          args.start_ms, args.end_ms, args.focus)
        else:
            if not args.inventory or not args.profile:
                p.error("--inventory --profile")
            data = json.loads(args.inventory.read_text(encoding="utf-8-sig"))
            if args.layout:
                current = check_layout(json.loads(args.layout.read_text("utf-8-sig")))
                if check_layout(data["scene"]["layout"]) != current:
                    raise ValueError("layout:changed")
            root = args.inventory.resolve().parent
            result = visual_report(data, args.source, args.output, args.profile, args.ffmpeg, root)
            if (root/"session.json").is_file():
                if (root/"versions").resolve() != root/"versions":
                    raise ValueError("versions")
                archive(root, args.output, data, result)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result.get("blockers")))


# C10: integrated ASS interfaces only.
RENDER_HEIGHTS = (540, 720, 1080, 1440, 2160)
RENDER_ENGINES = ("libass", "xy", "mod", "docker")


def interface_clock(plan):
    from fractions import Fraction
    pts = plan["pts_ms"]
    num, den = plan["fps"]
    first = plan["first_frame"]
    if (not isinstance(pts, list) or not pts or any(type(n) is not int or n < 0 for n in [first, num, den, *pts])
            or not num or not den):
        raise ValueError("interface:clock")
    changes = {}
    previous = -1
    for i, t in enumerate(pts):
        exact = Fraction((first + i) * den * 1000, num)
        if abs(exact - t) > 1:
            raise ValueError("interface:CFR")
        edge = int(min(t, exact) // 10) * 10
        if edge <= previous:
            raise ValueError("interface:precision")
        previous = max(t, exact)
        changes[ass_stamp(t)] = ass_stamp(edge)
    return changes


def ass_stamp(t):
    return f"{t//3600000}:{t//60000%60:02}:{t//1000%60:02}.{t//10%100:02}"


def interface_rights(items):
    if not isinstance(items, list) or not items:
        raise ValueError("interface:licenses")
    kinds = set()
    for item in items:
        if (not isinstance(item, dict) or not all(filled(item.get(k)) for k in
                ("name", "kind", "source", "license")) or not detail(item.get("terms"))
                or item.get("commercial") is not True or item.get("delivery") not in
                ("external", "licensed") or (item["delivery"] == "licensed" and not detail(item.get("notice")))):
            raise ValueError("interface:license")
        kinds.add(item["kind"])
    if not {"font", "code"} <= kinds or ("model" in kinds and "weights" not in kinds):
        raise ValueError("interface:scope")


def interface_review(result, proof, issues):
    try:
        cfg = result["plan"]["layout"]
        mode = cfg.get("render", "full")
        if (proof["render"] != mode or proof["ass_sha256"] != result["ass_sha256"]
                or not re.fullmatch("[a-f0-9]{64}", proof["ass_sha256"])):
            raise ValueError("interface:binding")
        interface_rights(proof["licenses"])
        n = proof["frames"]
        if type(n) is not int or n < 1 or not detail(proof["sync"]) or not detail(proof["cuts"]):
            raise ValueError("interface:proof")
        def check_row(row, label):
            if (type(row["frames"]) is not int or row["frames"] != n
                    or row["clock"] is not True or row["fit"] is not True
                    or not detail(row["evidence"]) or row["playback"] not in ("pass", "limited")
                    or (row["playback"] == "limited" and not detail(row.get("fallback")))):
                issues.append(f"interface:{label}")

        # Preserve existing development proofs. Never infer a test scope from artwork.
        if "local" in proof:
            row = proof["local"]
            if ("matrix" in proof or not filled(row["renderer"])
                    or type(row["height"]) is not int or row["height"] < 1):
                raise ValueError("interface:local")
            check_row(row, "local")
        else:
            for engine in RENDER_ENGINES:
                for h in RENDER_HEIGHTS:
                    check_row(proof["matrix"][engine][str(h)], f"{engine}:{h}")
    except (ValueError, KeyError, TypeError, AttributeError):
        issues.append("interface:evidence")


def light_shapes(mask, clean):
    """Quantize masked pixels, separating disconnected regions before rasterization."""
    import cv2 as cv
    import numpy as np
    if mask is None or clean is None or mask.shape != clean.shape[:2] or not mask.any():
        raise ValueError("interface:mask")
    mask = mask > 0
    y, x = np.where(mask)
    values = clean[y, x].astype("f")
    _, rev, counts = np.unique((values.astype("i") // 3) @ np.array([10000, 100, 1]),
                               return_inverse=True, return_counts=True)
    rev = rev.ravel()
    colors = np.stack([np.bincount(rev, weights=t) / counts for t in values.T], 1)
    cells, groups = [np.arange(len(colors))], []
    lut = np.zeros(len(colors), "i")
    while cells:
        ids = cells.pop()
        a, freq = colors[ids], counts[ids]
        mean = np.average(a, axis=0, weights=freq)
        disp = (a - mean) * [.83, 1.1, .9]
        axis = np.argmax(np.average(disp**2, axis=0, weights=freq))
        flag = a[:, axis] > mean[axis]
        if (freq.sum() > 85 and flag.any() and not flag.all() and
                (np.average((disp**2).sum(1), weights=freq) > (48 if len(colors) < 400 else 84)
                 or np.abs(disp).max() > 34)):
            cells.extend([ids[flag], ids[~flag]])
            continue
        lut[ids] = len(groups)
        groups.append((freq.sum(), "".join("%02X" % int(v) for v in np.rint(mean))))
    labels = lut[rev]
    cuts = np.split(np.argsort(labels), np.cumsum(np.bincount(labels))[:-1])
    for j in sorted(range(len(groups)), key=lambda i: -groups[i][0]):
        take = cuts[j]
        if len(take) < 3:
            continue
        xx, yy = x[take], y[take]
        left, top = max(0, xx.min()-2), max(0, yy.min()-2)
        zone = np.s_[top:yy.max()+3, left:xx.max()+3]
        part = np.zeros(mask[zone].shape, np.uint8)
        part[yy-top, xx-left] = 1
        part = cv.dilate(part, np.ones((3, 3), "uint8")) & mask[zone]
        part = cv.resize(part, None, fx=2, fy=2, interpolation=cv.INTER_NEAREST)
        contours = cv.findContours(part, cv.RETR_LIST, cv.CHAIN_APPROX_SIMPLE,
                                   offset=(int(2*left), int(2*top)))[0]
        polygons = []
        for contour in contours:
            if cv.contourArea(contour) < 8:
                continue
            points = cv.approxPolyDP(contour, 1.75, True).reshape(-1, 2).tolist()
            if len(points) >= 3:
                px, py = zip(*points)
                polygons.append((min(px), min(py), max(px), max(py), points))
        if polygons:
            yield groups[j][1], polygons


def light_tiles(polygons):
    def area(group):
        return ((max(p[2] for p in group)-min(p[0] for p in group)+1)//2+14) * (
                (max(p[3] for p in group)-min(p[1] for p in group)+1)//2+14)

    def split(group):
        best, cut = 3600, None
        total = area(group)
        if total > best:
            for axis in (1, 0):
                ordered = sorted(group, key=lambda p:p[axis])
                edge = ordered[0][axis+2]
                for j in range(1, len(ordered)):
                    if ordered[j][axis]-edge >= 20:
                        gain = total-area(ordered[:j])-area(ordered[j:])
                        if gain > best:
                            best, cut = gain, (ordered[:j], ordered[j:])
                    edge = max(edge, ordered[j][axis+2])
        if cut:
            return split(cut[0])+split(cut[1])
        return [group]

    tiles = split(polygons)
    for tile in tiles:
        dx = dy = 0
        paths = []
        if len(tiles) > 1:
            # Keep the original raster grid using a zero-area segment.
            x, y = (min(p[k] for p in polygons) for k in (0, 1))
            dx = x//2*2 + (min(p[0] for p in tile)-x)//32*32
            dy = y//2*2 + (min(p[1] for p in tile)-y)//32*32
            u, v = x%2, y%2
            paths.append(f"m{u} {v}l{u+1} {v+1} {u} {v}")
        for *_, points in tile:
            xy = [f"{x-dx} {y-dy}" for x,y in points]
            paths.append("m"+xy[0]+"l"+" ".join(xy[1:]))
        yield dx//2, dy//2, "".join(paths)


def interface_copy(source, plan, layout, root):
    """Work only inside a declared interval and on designated ASS styles."""
    check_layout(layout)
    interface_rights(plan["licenses"])
    changes = interface_clock(plan)
    pts = plan["pts_ms"]
    start, end = ass_stamp(pts[0]), ass_stamp(plan["end_ms"])
    if plan["end_ms"]//10*10 <= pts[-1]:
        raise ValueError("interface:end")
    if not isinstance(plan["layers"], list) or not all(filled(x) for x in plan["layers"]):
        raise ValueError("interface:layers")
    styles = set(plan["layers"])
    mask_style = plan["mask_style"]
    if not styles or mask_style in styles or "Default" in styles or mask_style == "Default":
        raise ValueError("interface:styles")
    light = layout.get("render", "full") == "light"
    headers, masks, labels, lines = set(), {}, 0, []
    for line in source.splitlines():
        if line.startswith("Style:"):
            headers.add(line.split(":", 1)[1].split(",")[0].strip())
        if line.startswith("Dialogue:"):
            row = line.split(",", 9)
            if len(row) != 10:
                raise ValueError("interface:event")
            style = row[3]
            if (style in styles or style == mask_style) and start <= row[1] < end:
                if not row[1] < row[2] <= end or row[1] not in changes or (row[2] != end and row[2] not in changes):
                    raise ValueError("interface:boundary")
                old = row[1]
                row[1], row[2] = changes[old], changes.get(row[2], row[2])
                if style == mask_style:
                    if not re.search(r"\\p[1-9]", row[-1]) or split_art(row[-1])[0].strip():
                        raise ValueError("interface:drawing")
                    if old in masks and masks[old][:3] != row[:3]:
                        raise ValueError("interface:mask interval")
                    masks[old] = row
                    if light:
                        continue
                else:
                    pos = re.search(r"\\pos\((\d+),(\d+)\)", row[-1])
                    if pos and int(pos[1]) >= plan["left"] and r"\an4" in row[-1]:
                        tags, sep, text = row[-1].partition("}")
                        if not sep or "{" in text or r"\fn" not in tags or r"\fscx" not in tags:
                            raise ValueError("interface:label")
                        tags = re.sub(r"\\fn[^\\}]+", lambda _:r"\fnLiberation Sans", tags)
                        scale = plan.get("scales", {}).get(text)
                        if scale is not None:
                            if type(scale) is not int or not 1 <= scale <= 200:
                                raise ValueError("interface:scale")
                            tags = re.sub(r"\\fscx[\d.]+", lambda _:rf"\fscx{scale}", tags)
                        row[-1] = tags + sep + text
                        labels += 1
                line = ",".join(row)
        lines.append(line)
    if not masks or not labels or mask_style not in headers:
        raise ValueError("interface:empty")
    if light:
        import cv2
        x, y = plan["origin"]
        if type(x) is not int or type(y) is not int:
            raise ValueError("interface:origin")
        for i, t in enumerate(pts, 1):
            stamp = ass_stamp(t)
            if stamp not in masks:
                continue
            row = masks[stamp]
            if row[2] != (changes[ass_stamp(pts[i])] if i < len(pts) else end):
                raise ValueError("interface:one mask group per frame")
            files = [root / plan[k] / f"{i:03}.png" for k in ("masks", "clean")]
            before = len(lines)
            for color, polygons in light_shapes(cv2.imread(str(files[0]), 0), cv2.imread(str(files[1]))):
                for dx, dy, path in light_tiles(polygons):
                    tag = (rf"{{\an7\pos({x+dx+.25},{y+dy+.25})"
                           rf"\bord0\shad0\p2\c&H{color}&}}")
                    lines.append(",".join(row[:-1]+[tag+path]))
            if len(lines) == before:
                raise ValueError("interface:no contours")
    return "\n".join(lines)+"\n"


def interface_cli(argv):
    p = argparse.ArgumentParser(description="ASS interface / C10")
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--layout", type=Path, required=True)
    a = p.parse_args(argv)
    try:
        plan = json.loads(a.plan.read_text("utf-8-sig"))
        layout = json.loads(a.layout.read_text("utf-8-sig"))
        if a.source.suffix.lower() != ".ass" or a.output.suffix.lower() != ".ass":
            raise ValueError("ASS")
        data = interface_copy(a.source.read_text("utf-8-sig"), plan, layout, a.plan.parent)
        with a.output.open("x", encoding="utf-8-sig", newline="\n") as stream:
            stream.write(data)
    except (ValueError, OSError, KeyError, TypeError, AttributeError, ImportError) as exc:
        p.error(str(exc))
    return 0


def interface_fit(lines, plan, draw, heights=(1080,)):
    """Check the right edge of each horizontal label, retaining intentional viewport clips."""
    samples, rows = {}, []
    lower = min(interface_clock(plan).values())
    for line in lines:
        if not line.startswith("Dialogue:") or r"\fnLiberation Sans" not in line:
            continue
        fields = line.split(",", 9)
        if fields[3] not in plan["layers"] or not (
                lower <= fields[1] < ass_stamp(plan["end_ms"])):
            continue
        tags, text = fields[-1].split("}", 1)
        if r"\an4" not in tags or "{" in text or r"\N" in text:
            raise ValueError("interface:label")
        x = int(re.search(r"\\pos\((\d+),", tags)[1])
        clip = re.search(r"\\clip\(m ([\d l]+)\)", tags)
        if not clip:
            raise ValueError("interface:polygon")
        edge = min(v for v in map(int, re.findall(r"\d+", clip[1])[::2]) if v >= plan["right_min"])
        size, scale = [int(re.search(pattern, tags)[1]) for pattern in (r"\\fs(\d+)", r"\\fscx(\d+)")]
        if (r"\b1" not in tags or size > 48 or re.search(r"\\(?:fr|fax|fay|fsp|t\()", tags)):
            raise ValueError("interface:unsupported transform")
        key = (text, size, scale)
        rows.append((x, edge, samples.setdefault(key, len(samples))))
    if not rows:
        raise ValueError("interface:no labels")
    header = [l for l in lines if not l.startswith(("Dialogue:", "Comment:"))]
    if not all(f"PlayRes{k}: {n}" in header for k,n in (("X",1920),("Y",1080))):
        raise ValueError("interface:1920x1080 script")
    margins = {}
    for h in heights:
        widths = []
        for start in range(0, len(samples), 10):
            batch = list(samples)[start:start+10]
            chart = header.copy()
            for i, (text, size, scale) in enumerate(batch):
                chart.append(rf"Dialogue: 0,0:00:00.00,0:00:01.00,{plan['layers'][0]},,0,0,0,,"
                             rf"{{\an4\pos(100,{54+i*108})\fnLiberation Sans\fs{size}\b1\bord1.1"
                             rf"\shad0\blur0.55\fscx{scale}\1c&HFFFFFF&\3c&HFFFFFF&}}{text}")
            pixels = draw(h, "\n".join(chart)+"\n")
            width = h*16//9
            if len(pixels) != width*h:
                raise ValueError("interface:raster")
            for i in range(len(batch)):
                right = max((j % width for j in range(i*h//10*width, (i+1)*h//10*width)
                             if pixels[j] > 6), default=-1)
                if right < 0 or right >= width-1:
                    raise ValueError("interface:measure")
                widths.append((right+1)*1080/h-100)
        gap = min(edge-x-widths[index] for x,edge,index in rows)
        if gap < 0:
            raise ValueError(f"interface:overflow:{h}")
        margins[str(h)] = round(gap, 2)
    return margins


def interface_test(argv):
    import shutil
    import subprocess
    import tempfile
    parser = argparse.ArgumentParser(description="ASS / libass")
    parser.add_argument("source", type=Path)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--height", type=int, help="Local delivery height (default 1080, 16:9)")
    parser.add_argument("--development", action="store_true",
                        help="Opt in to the multi-resolution benchmark for development or explicit requests")
    parser.add_argument("--image", help="Local Docker image with FFmpeg (requires --development)")
    args = parser.parse_args(argv)
    if args.image is not None and (not args.development or not args.image):
        parser.error("--image requires --development and a local image name")
    if args.height is not None and (args.development or not 0 < args.height <= 8640 or args.height % 18):
        parser.error("--height requires local mode and an even 16:9 frame (multiple of 18, up to 8640)")
    heights = RENDER_HEIGHTS if args.development else (args.height or 1080,)
    try:
        plan = json.loads(args.plan.read_text("utf-8-sig"))
        interface_rights(plan["licenses"])
        interface_clock(plan)
        pts = plan["pts_ms"]
        lines = args.source.read_text("utf-8-sig").splitlines()
        report = dict(ass_sha256=digest(args.source), video_sha256=digest(args.video),
                      frames=len(pts), image=args.image, fonts={}, results=[])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"fonts").mkdir()
            for weight in ("Regular", "Bold"):
                font = args.fonts/f"LiberationSans-{weight}.ttf"
                report["fonts"][font.name] = digest(font)
                shutil.copyfile(font, root/"fonts"/font.name)
            shutil.copyfile(args.source, root/"test.ass")
            if args.image:
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./:_@-]*", args.image):
                    raise ValueError("interface:image")
                shutil.copyfile(args.video, root/"clip.mkv")
            video = "clip.mkv" if args.image else str(args.video.resolve())
            binary = str(Path(args.ffmpeg).resolve()) if Path(args.ffmpeg).is_file() else args.ffmpeg

            def execute(opts, cpu="2", mem="1024m"):
                command = [binary]
                if args.image:
                    command = ["docker", "run", "--rm", "--pull=never", "--network=none",
                               "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                               "--tmpfs=/tmp:rw,noexec,nosuid,size=64m", "-e", "XDG_CACHE_HOME=/tmp",
                               "--cpus", cpu, "--memory", mem, "--memory-swap", mem,
                               "--mount", f"type=bind,source={root},target=/in,readonly",
                               "-w", "/in", "--entrypoint", "ffmpeg", args.image]
                p = subprocess.run(command+["-nostdin", "-hide_banner", "-nostats"]+opts, cwd=root,
                                   capture_output=True, timeout=300)
                log = p.stderr.decode("utf8", "replace")
                if p.returncode or not re.search(r"fontselect: \(Liberation Sans.*LiberationSans-Bold", log):
                    raise ValueError("interface:renderer/font")
                return p.stdout, log

            def draw(h, text):
                (root/"ruler.ass").write_text(text, "utf-8-sig")
                return execute(["-f", "lavfi", "-i", f"color=black:s={h*16//9}x{h}",
                                "-vf", "ass=ruler.ass:fontsdir=fonts,format=gray", "-frames:v", "1",
                                "-threads", "1", "-f", "rawvideo", "-"])[0]

            report["scope"] = "development" if args.development else "local"
            report["right_gap"] = interface_fit(lines, plan, draw, heights)
            limits = [("2","1024m"), ("1","768m"), ("0.5","512m")] if args.image else [("2","1024m")]
            for cpu, mem in limits:
                for h in heights:
                    render = "ass=test.ass:fontsdir=fonts"
                    if args.development:
                        render = f"bench=start,{render},bench=stop"
                    vf = (f"trim=start={pts[0]/1000}:end={plan['end_ms']/1000},"
                          f"scale={h*16//9}:{h},format=yuv420p,{render},settb=1/1000,showinfo")
                    threads = "2" if cpu == "2" else "1"
                    _, log = execute(["-threads", threads, "-filter_threads", threads, "-copyts",
                                      "-i", video, "-an", "-frames:v", str(len(pts)), "-vf", vf,
                                      "-fps_mode", "passthrough", "-f", "null", "-"], cpu, mem)
                    times = [int(t) for t in re.findall(r"\bpts:\s*(-?\d+)",log)]
                    bench = [1000*float(t) for t in re.findall(r"\bt:([\d.]+) avg:",log)]
                    if times != pts or (args.development and len(bench) != len(pts)):
                        raise ValueError(f"interface:PTS:{h}")
                    row = dict(height=h, clock=True, frames=len(times))
                    if args.development:
                        row.update(cpu=cpu, memory=mem if args.image else None,
                                   mean_ms=sum(bench)/len(bench), peak_ms=max(bench))
                    report["results"].append(row)
        write_new(args.output, report)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))
    return 0



# End C10.
def main(argv=None):
    import sys
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "interface":
        return interface_cli(argv[1:])
    if argv and argv[0] == "interface-test":
        return interface_test(argv[1:])
    if argv and argv[0] == "layout":
        return layout_cli(argv[1:])
    if argv and argv[0] == "scene":
        return scene_cli(argv[1:])
    if argv and argv[0] in ("scan", "visual", "prepare", "freeze"):
        return visual_main(argv)
    parser = argparse.ArgumentParser(description=__doc__, epilog="Vídeos e imagens — scan --help / visual --help")
    parser.add_argument("file", metavar="arquivo", type=Path)
    parser.add_argument("--perfil", dest="profile", required=True, choices=PROFILES)
    parser.add_argument("--fonte", dest="source", type=Path)
    parser.add_argument("--estrito", dest="strict", action="store_true")
    for name in ("width", "lines", "cps", "min-ms", "max-ms"):
        option = {"width": "largura", "lines": "linhas"}.get(name, name)
        parser.add_argument("--" + option, dest=name.replace("-", "_"), type=int)
    parser.add_argument("--glossario", dest="glossary", type=Path)
    parser.add_argument("--ffmpeg", type=Path)
    args = vars(parser.parse_args(argv))
    try:
        path = args.pop("file")
        cues = read(path)
        glossary = args.pop("glossary")
        exe = args.pop("ffmpeg")
        if glossary:
            args["glossary"] = json.loads(glossary.read_text(encoding="utf-8-sig"))
        if exe:
            args["render"] = renderer(path, exe)
        source = args.pop("source")
        strict = args.pop("strict")
        result = audit(cues, source=read(source) if source else None, **args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result["issues"] if strict else result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
