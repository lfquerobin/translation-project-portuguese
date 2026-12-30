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
        if cue.end > cue.start:
            changes.extend([(cue.start, 1, i), (cue.end, 0, i)])
    previous, peaks = 0, []
    for t, opening, i in sorted(changes):
        rate = sum(active.values())
        if t > previous and len(active) > 1 and rate > limit:
            peaks.append(dict(start=previous, end=t, events=sorted(active), cps=round(rate, 2)))
        if opening:
            cue = cues[i-1]
            visible = unicodedata.normalize("NFC", cue.text)
            size = sum(c not in "\r\n" and unicodedata.category(c) != "Cf" for c in visible)
            active[i] = size * 1000 / (cue.end - cue.start)
        else:
            active.pop(i)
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
        qa = audit(cues, profile, render=renderer(output, exe) if exe and output.suffix.lower() == '.ass' else None)
        if not cues or qa["errors"] or any(c.end > total for c in cues):
            issues.append("technical")
        qa["peaks"] = reading_peaks(cues, qa["limits"]["cps"])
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
            if cue.controls[0]["style"] in styles and i not in linked:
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
    p.add_argument("--profile", choices=[*PROFILES, "image"])
    p.add_argument("--ffmpeg", type=Path)
    p.add_argument("--ocr", type=Path)
    p.add_argument("--languages", default="jpn+eng")
    p.add_argument("--start-ms", type=int, default=0)
    p.add_argument("--end-ms", type=int)
    args = p.parse_args(argv)
    try:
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


def main(argv=None):
    import sys
    argv = sys.argv[1:] if argv is None else argv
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
