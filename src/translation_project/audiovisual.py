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


def ass_events(data):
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
            if any(re.search(r"\\p[1-9]", t) for t in tags):
                raise ValueError(f"Confira separadamente o desenho ASS na linha {n}")
            alignment = re.findall(r"\\an([1-9])", "".join(tags))
            pos = alignment[-1] if alignment else style.get("alignment", "2")
            text = re.sub(r"\\[Nn]", "\n", OVERRIDE.sub("", raw)).replace(r"\h", " ")
            yield Cue(start, end, text, (row, tags), pos, style, canvas,
                      bool(re.search(r"\\(?:pos|move)\(", "".join(tags))))


def read(path):
    if path.suffix.lower() in (".ttml", ".imsc", ".dfxp", ".ssa"):
        import runpy
        return runpy.run_path(str(Path(__file__).with_name("screen.py")))["cues_for"](path)
    data = path.read_text(encoding="utf-8-sig")
    kind = path.suffix.lower()
    if kind == ".ass":
        cues = list(ass_events(data))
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

    def finish():
        if len(group) < 2:
            return
        start = cues[group[0]-1].start
        duration = max(cues[i-1].end for i in group)-start
        speed = sum(lengths[i-1] for i in group)*1000/duration
        if speed > policy["cps"]:
            add(group[0], "combined_cps", dict(cues=group, cps=round(speed, 2)))

    for i,c in sorted(enumerate(cues, 1), key=lambda p: p[1].start):
        if c.end <= c.start:
            continue
        active = [(j,d) for j,d in active if d.end > c.start]
        if not active:
            finish()
            group = []
        group.append(i)
        for j,d in active:
            placed = c.placed or d.placed
            if placed or render:
                end = min(d.end,c.end)
                if render:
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
    exe = str(Path(executable).resolve())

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
            if cue.controls != ref.controls or cue.position != ref.position:
                add(i, "controls", i, True)

            if cue.style != ref.style or cue.canvas != ref.canvas:
                add(i, "style", i, True)
            bidi = r"[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]"
            if re.findall(bidi, cue.text) != re.findall(bidi, ref.text):
                add(i, "direction", i, True)
    editorial(cues, source, {} if glossary is None else glossary, add)
    simultaneous(cues, lengths, policy, add, render)
    return dict(profile=profile, limits=policy, events=len(cues),
                errors=sum(item["error"] for item in issues),
                counts=Counter(item["code"] for item in issues), issues=issues)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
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
